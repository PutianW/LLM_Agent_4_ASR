"""OWSM-CTC v4 front end: greedy h0, n-best, word times and word confidences for every segment of a split.

Usage (long runs from a tmux window through scripts/tmux_run.sh, which tees into exp/<run_id>/run.log):
  python -I asr/frontend.py --split dev --config configs/owsm_ctc.yaml --run-id <run_id> [--limit N] [--out PATH]

Writes cache/frontend/<split>.jsonl (or --out), one record per segment, in manifest order:
  utt_id, call, t0, t1  as in the manifest; the audio [t0, t1] is zero-padded to 30 s, the window the model was trained on
                        (without padding the model writes clearly worse text)
  h0           greedy (best-path) transcript: frame-wise argmax of the CTC head, repeats and blanks removed; equal to
               espnet's Speech2Text.best_path on the padded audio
  words        h0's words (split on spaces, cased, with punctuation as OWSM writes them); spans and edits index these
  word_times   [start, end] of each word in seconds of the call, from a CTC forced alignment of h0's tokens (its
               alphanumeric tokens: the model writes a final period at the last frame of the padded window), within [t0, t1]
  word_conf    per word, the lowest token probability inside it, where a token's probability is the mean posterior of
               the frames the alignment gives it; punctuation-only tokens at a word's edge are left out
  tokens, token_word, token_conf   h0's token ids, the word each one belongs to, and each token's probability
  h0_logp      CTC log-likelihood of h0's tokens, summed over all alignments
  nbest        up to `nbest` distinct texts from a CTC prefix beam search, rescored with their exact CTC
               log-likelihood and sorted by it, best first: [{text, logp}]
  n_frames, decode_s
A <split>.meta.json beside the output records the config and the manifest's SHA-256; a later run with another config
or manifest refuses to append (move the old decode aside first).

espnet's own CTC prefix search (Speech2Text.__call__ on a CTC-only model) scores the whole 50k vocabulary at every
output step and took 4-7 s per segment on the L40S; the frame-synchronous prefix beam search here prunes each frame
to its likely tokens, works on the same log-probabilities, and takes a few hundredths of a second.
"""
import argparse
import heapq
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402

from scripts.runlib import (JsonlWriter, SPLITS, done_ids, file_sha256, get_logger, git_describe,  # noqa: E402
                            load_config, make_run_id, manifest_path, read_jsonl)

NEG = -1e30


def _lae(a, b):
    """log(exp(a) + exp(b))"""
    if a < b:
        a, b = b, a
    if b <= NEG:
        return a
    return a + math.log1p(math.exp(b - a))


def _has_alnum(s):
    return any(ch.isalnum() for ch in s)


class OwsmCtc:
    """OWSM-CTC with the pieces the front end and the ASR tools share: log-probabilities of a padded window,
    greedy decoding, prefix beam search, CTC scoring of a token sequence and forced alignment."""

    def __init__(self, cfg):
        from espnet2.bin.s2t_inference import Speech2Text
        self.cfg = cfg
        self.s2t = Speech2Text.from_pretrained(cfg['model'], device=cfg['device'], dtype=cfg['dtype'],
                                               lang_sym=cfg['lang_sym'], task_sym=cfg['task_sym'],
                                               beam_size=1, nbest=1)
        assert self.s2t.ctc_only, 'expected a CTC-only (OWSM-CTC) checkpoint'
        self.model = self.s2t.s2t_model
        self.blank = self.model.blank_id
        self.sr = int(self.s2t.sample_rate or 16000)
        self.pad_len = int(round(cfg['pad_to_s'] * self.sr))
        self.shift = float(cfg['frame_shift_s'])
        self.token_list = list(self.model.token_list)
        self.special = [t.startswith('<') and t.endswith('>') for t in self.token_list]

    # ---- model ----------------------------------------------------------------------------------
    @torch.inference_mode()
    def log_probs(self, audio, text_prev='<na>'):
        """(frames, vocab) CTC log-probabilities of one window of 16 kHz audio, zero-padded to the training length.
        text_prev is the model's text prompt ("<na>" for none); redecode_with_hints passes hint words here."""
        if len(audio) > self.pad_len:
            raise ValueError(f'{len(audio) / self.sr:.2f} s of audio is longer than the {self.cfg["pad_to_s"]} s window')
        x = np.zeros(self.pad_len, dtype=np.float32)
        x[:len(audio)] = audio
        speech = torch.from_numpy(x)[None].to(getattr(torch, self.cfg['dtype']))
        batch = self.s2t._ctc_batch(speech, text_prev, None, None)
        enc, _ = self.model.encode(**batch)
        if isinstance(enc, tuple):
            enc = enc[0]
        frames = self.model.frames(enc, batch['prefix'])  # drop the <lang> and <task> positions
        return self.model.ctc.log_softmax(frames)[0].float()

    # ---- tokens and text ------------------------------------------------------------------------
    def text_to_ids(self, text):
        ids = self.s2t.converter.tokens2ids(self.s2t.tokenizer.text2tokens(text))
        return [i for i in ids if i != self.blank]

    def ids_to_text(self, ids):
        return ' '.join(w for w, _ in self.words(ids))

    def words(self, ids):
        """Group token ids into words the way SentencePiece writes them (a piece starting with '▁' starts a word):
        [(word, [positions in ids])]. Special symbols are skipped; a lone '▁' joins the word after it."""
        out = []
        for k, i in enumerate(ids):
            if self.special[i]:
                continue
            piece = self.token_list[i]
            if piece.startswith('▁'):
                piece = piece[1:]
                if out and out[-1][0] == '':
                    out[-1][0] = piece
                    out[-1][1].append(k)
                else:
                    out.append([piece, [k]])
            elif out:
                out[-1][0] += piece
                out[-1][1].append(k)
            else:
                out.append([piece, [k]])
        if out and out[-1][0] == '':  # a lone '▁' at the end
            last = out.pop()
            if out:
                out[-1][1].extend(last[1])
        return [(w, pos) for w, pos in out]

    # ---- decoding -------------------------------------------------------------------------------
    def greedy(self, lp):
        ids = torch.unique_consecutive(lp.argmax(-1)).tolist()
        return [i for i in ids if i != self.blank and not self.special[i]]

    def prefix_beam_search(self, lp, beam, topk, prune_logp):
        """CTC prefix beam search, frame-synchronous, over each frame's `topk` most likely tokens whose
        log-probability is above `prune_logp`. Returns [(token ids, log P(ids | audio))], best first."""
        vals, idx = lp.topk(topk + 1, dim=-1)
        keep = vals > prune_logp
        cols = torch.unique(torch.cat([idx[keep], torch.tensor([self.blank], device=lp.device)]))
        sub = lp[:, cols].double().cpu().numpy()
        cols = cols.tolist()
        col_of = {c: k for k, c in enumerate(cols)}
        b = col_of[self.blank]
        idx, keep = idx.cpu().numpy(), keep.cpu().numpy()
        beams = {(): (0.0, NEG)}  # prefix (column indices) -> (log p ending in blank, log p ending in its last token)
        for t in range(sub.shape[0]):
            row = sub[t]
            pblank = row[b]
            cands = [col_of[int(c)] for c, kk in zip(idx[t], keep[t])
                     if kk and int(c) != self.blank and not self.special[int(c)]]
            nxt = {}

            def add(prefix, pb, pnb):
                old = nxt.get(prefix)
                nxt[prefix] = (pb, pnb) if old is None else (_lae(old[0], pb), _lae(old[1], pnb))

            for prefix, (pb, pnb) in beams.items():
                ptot = _lae(pb, pnb)
                add(prefix, ptot + pblank, NEG)
                if prefix:
                    add(prefix, NEG, pnb + row[prefix[-1]])
                for c in cands:
                    if prefix and c == prefix[-1]:
                        add(prefix + (c,), NEG, pb + row[c])  # a repeated token needs a blank in between
                    else:
                        add(prefix + (c,), NEG, ptot + row[c])
            if len(nxt) > beam:
                nxt = dict(heapq.nlargest(beam, nxt.items(), key=lambda kv: _lae(*kv[1])))
            beams = nxt
        ranked = sorted(((_lae(*v), p) for p, v in beams.items()), reverse=True)
        return [([cols[k] for k in p], s) for s, p in ranked]

    def nbest(self, lp):
        """Distinct texts of the beam, rescored with their exact CTC log-likelihood (the pruned search only gives a
        lower bound), best first, at most `nbest` of them."""
        seen, out = set(), []
        for ids, _ in self.prefix_beam_search(lp, self.cfg['beam_size'], self.cfg['beam_topk'],
                                              self.cfg['beam_prune_logp']):
            text = self.ids_to_text(ids)
            if text in seen:
                continue
            seen.add(text)
            logp = self.ctc_logp(lp, ids)
            out.append({'text': text, 'logp': None if logp is None else round(logp, 3)})
        out.sort(key=lambda x: -1e30 if x['logp'] is None else x['logp'], reverse=True)
        return out[:self.cfg['nbest']]

    # ---- scoring and alignment ------------------------------------------------------------------
    def _restrict(self, lp, ids):
        """The columns of ids and the blank only, which is all CTC scoring and alignment read."""
        cols = sorted(set(ids) | {self.blank})
        remap = {c: k for k, c in enumerate(cols)}
        return lp[:, cols].cpu(), [remap[i] for i in ids], remap[self.blank]

    def ctc_logp(self, lp, ids):
        """log P(ids | audio) under CTC, summed over all alignments; None when ids cannot fit in the frames."""
        if not ids:
            return float(lp[:, self.blank].sum())
        sub, tgt, blank = self._restrict(lp, ids)
        nll = F.ctc_loss(sub[:, None, :], torch.tensor([tgt]), torch.tensor([sub.shape[0]]), torch.tensor([len(tgt)]),
                         blank=blank, reduction='sum', zero_infinity=False)
        v = -float(nll)
        return v if math.isfinite(v) else None

    def align(self, lp, ids):
        """Viterbi CTC alignment of ids: per token (first frame, last frame + 1, mean posterior of its frames)."""
        import torchaudio.functional as taf
        if not ids:
            return []
        sub, tgt, blank = self._restrict(lp, ids)
        labels, scores = taf.forced_align(sub[None], torch.tensor([tgt], dtype=torch.int32), blank=blank)
        spans = taf.merge_tokens(labels[0], scores[0].exp(), blank=blank)
        assert len(spans) == len(ids), (len(spans), len(ids))
        return [(int(s.start), int(s.end), float(s.score)) for s in spans]

    # ---- one segment ----------------------------------------------------------------------------
    @torch.inference_mode()
    def decode(self, audio, seg):
        t_start = time.time()
        lp = self.log_probs(audio)
        ids = self.greedy(lp)
        words = self.words(ids)
        spans = self.align(lp, ids)
        token_word = [0] * len(ids)
        for w, (_, pos) in enumerate(words):
            for k in pos:
                token_word[k] = w
        word_times, word_conf = [], []
        for w, pos in words:
            core = [k for j, k in enumerate(pos)
                    if _has_alnum(self.token_list[ids[k]].lstrip('▁')) or 0 < j < len(pos) - 1]
            core = core or pos
            word_conf.append(round(min(spans[k][2] for k in core), 4))
            # times from the same tokens: the model writes a final period at the last frame of the padded window
            start = min(max(seg['t0'] + spans[core[0]][0] * self.shift, seg['t0']), seg['t1'])
            end = min(max(seg['t0'] + spans[core[-1]][1] * self.shift, start), seg['t1'])
            word_times.append([round(start, 2), round(end, 2)])
        h0_logp = self.ctc_logp(lp, ids)
        return {
            'utt_id': seg['utt_id'], 'call': seg['call'], 't0': seg['t0'], 't1': seg['t1'],
            'h0': ' '.join(w for w, _ in words),
            'words': [w for w, _ in words],
            'word_times': word_times,
            'word_conf': word_conf,
            'tokens': ids,
            'token_word': token_word,
            'token_conf': [round(s[2], 4) for s in spans],
            'h0_logp': None if h0_logp is None else round(h0_logp, 3),
            'nbest': self.nbest(lp),
            'n_frames': int(lp.shape[0]),
            'decode_s': round(time.time() - t_start, 3),
        }


def read_call_audio(path, sr):
    import soundfile as sf
    audio, rate = sf.read(path, dtype='float32', always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if rate != sr:
        raise ValueError(f'{path}: {rate} Hz, expected {sr}')
    return audio


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--split', required=True, choices=SPLITS)
    ap.add_argument('--config', default='configs/owsm_ctc.yaml')
    ap.add_argument('--run-id', help='exp/<run_id>/ of this run (scripts/tmux_run.sh passes it)')
    ap.add_argument('--limit', type=int, default=0, help='first N segments only (tests)')
    ap.add_argument('--out', help='output path (default: <out_dir>/<split>.jsonl from the config)')
    ap.add_argument('--manifest', help='manifest to decode (default: data/earnings21/<split>.jsonl)')
    args = ap.parse_args()
    log = get_logger()
    cfg = load_config(args.config)
    run_id = args.run_id or make_run_id('frontend', args.split, args.config, f'lim{args.limit}' if args.limit else '')
    log.info('[code] %s', git_describe())
    log.info('[run] %s split=%s config=%s limit=%s', run_id, args.split, args.config, args.limit or 'none')

    out = Path(args.out or Path(cfg['out_dir']) / f'{args.split}.jsonl')
    out.parent.mkdir(parents=True, exist_ok=True)
    meta_path = out.with_name(out.stem + '.meta.json')
    man_file = Path(args.manifest) if args.manifest else manifest_path(args.split)
    man_sha = file_sha256(man_file)
    if meta_path.exists():
        old = json.loads(meta_path.read_text())
        if old['config'] != cfg or old.get('manifest_sha256') != man_sha:
            log.error('[stop] %s was written with another config or manifest; move it aside before decoding again', out)
            return 2
    elif out.exists() and out.stat().st_size > 0:
        log.error('[stop] %s exists without %s; move it aside before decoding again', out, meta_path.name)
        return 2
    else:
        meta_path.write_text(json.dumps({'config': cfg, 'config_path': args.config, 'manifest_sha256': man_sha,
                                         'run_id': run_id, 'code': git_describe()}, indent=1) + '\n')

    segs = read_jsonl(man_file)
    if args.limit:
        segs = segs[:args.limit]
    done = done_ids(out)
    todo = [g for g in segs if g['utt_id'] not in done]
    log.info('[resume] %d of %d segments already in %s; %d to decode', len(segs) - len(todo), len(segs), out, len(todo))
    if not todo:
        log.info('[metrics] split=%s segments=%d decoded=0 (nothing to do)', args.split, len(segs))
        return 0

    t_load = time.time()
    fe = OwsmCtc(cfg)
    log.info('[model] %s loaded in %.1f s on %s (%s)', cfg['model'], time.time() - t_load, cfg['device'], cfg['dtype'])
    writer = JsonlWriter(out)
    t_run, n, audio_s, cur_call, wav = time.time(), 0, 0.0, None, None
    n_words = n_nbest = 0
    for g in todo:
        if g['call'] != cur_call:
            wav = read_call_audio(str(Path(cfg['audio_dir']) / f"{g['call']}.wav"), fe.sr)
            cur_call = g['call']
        a, b = int(round(g['t0'] * fe.sr)), min(len(wav), int(round(g['t1'] * fe.sr)))
        rec = fe.decode(wav[a:b], g)
        writer.write(rec)
        n += 1
        audio_s += (b - a) / fe.sr
        n_words += len(rec['words'])
        n_nbest += len(rec['nbest'])
        k = len(segs) - len(todo) + n
        if k % 50 == 0:
            log.info('[progress] %d/%d', k, len(segs))
    writer.close()
    wall = time.time() - t_run
    log.info('[metrics] split=%s segments=%d decoded=%d audio_h=%.3f h0_words=%d nbest_texts=%d wall_s=%.1f '
             'rtf=%.4f s_per_seg=%.3f gpu_h=%.3f', args.split, len(segs), n, audio_s / 3600, n_words, n_nbest, wall,
             wall / max(audio_s, 1e-9), wall / n, wall / 3600)
    return 0


if __name__ == '__main__':
    sys.exit(main())
