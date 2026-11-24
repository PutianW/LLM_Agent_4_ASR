"""Give times to the tokens ConEC left untimed, with a CTC forced alignment on OWSM-CTC v4 (data preparation).

Usage (GPU, from the repo root; data/ holds untrusted downloads, so -I):
  python -I data_prep/earnings21/align_untimed.py [--calls ID ...] [--config configs/owsm_ctc.yaml]
Writes data/earnings21/align/<call>.json: {"times": {"<row>": [start, end], ...}, "stats": {...}}, times in seconds of
the call for the untimed rows of raw/conec_e21/ts/<call>.nlp (row numbers as in build_manifests.py: header not counted).
It prints counts and timings only.

Why: ConEC gives no time to any token that carries punctuation and to some others (32% of all tokens), so a sentence's
first and last words are usually untimed. Placing them by duration guesses put segment boundaries inside words on dev
(a name before a comma cut off, a sentence-final word pushed into the next segment). Here each run of untimed tokens
is aligned to the audio between the timed tokens around it, which pin the run at both ends:
1. The CTC log-probabilities of the whole call are computed the way espnet's Speech2Text.ctc_log_probs buffers a long
   recording (30 s windows with 2 s of context on each side, the middle 26 s kept), restricted to the token ids that
   the call's reference uses.
2. For each run, the window from the timed token before it to the timed token after it (0.3 s more on each side) is
   aligned with the text [token before] + run + [token after]; punctuation is left out (ConEC keeps it in its own
   column, and a model need not write it), and tags such as <inaudible> are skipped.
3. A token's time is its first aligned frame to its last aligned frame + 1; CTC marks a token by a short spike, so the
   end is extended by 0.12 s, never past the next token's start.
A run whose text cannot fit in its window keeps no times (build_manifests.py then estimates them).
"""
import argparse
import json
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from asr.frontend import OwsmCtc, read_call_audio  # noqa: E402
from scripts.runlib import get_logger, git_describe, load_config  # noqa: E402

RAW = Path('data/earnings21/raw')
OUT = Path('data/earnings21/align')
TAG_RE = re.compile(r'^<[^>]*>$')
PAD_S = 0.3          # audio added on each side of a run's window
END_EXT_S = 0.12     # a CTC spike marks a token early: extend its end by this much
FREE_WINDOW_S = 12.0  # window length for a run with a timed token on one side only


def read_rows(path):
    with open(path, encoding='utf-8') as f:
        rows = [line.rstrip('\n').split('|') for line in f][1:]
    return [r for r in rows if len(r) == 8]


@torch.inference_mode()
def call_log_probs(fe, audio, cols, batch=8):
    """(frames, len(cols)) CTC log-probabilities of a whole recording: espnet's ctc_log_probs buffering, restricted
    to the columns `cols` (the full vocabulary of a one-hour call would take 11 GB)."""
    fps = 1.0 / fe.shift
    buffer_frames, context_frames = round(30.0 * fps), round(2.0 * fps)
    chunk_frames = buffer_frames - 2 * context_frames
    buffer_len, chunk_len, context = fe.pad_len, int(round(26.0 * fe.sr)), int(round(2.0 * fe.sr))
    padded = np.pad(audio, (context, context))
    buffers = []
    for start in range(0, len(padded), chunk_len):
        buf = padded[start:start + buffer_len]
        if len(buf) < buffer_len:
            buffers.append(np.pad(buf, (0, buffer_len - len(buf))))
            break
        buffers.append(buf)
    col_t = torch.tensor(cols, device=fe.cfg['device'])
    kept = []
    for k in range(0, len(buffers), batch):
        x = torch.from_numpy(np.stack(buffers[k:k + batch])).to(getattr(torch, fe.cfg['dtype']))
        b = fe.s2t._ctc_batch(x, '<na>', None, None)
        enc, _ = fe.model.encode(**b)
        if isinstance(enc, tuple):
            enc = enc[0]
        lp = fe.model.ctc.log_softmax(fe.model.frames(enc, b['prefix'])).float()
        assert lp.size(1) >= context_frames + chunk_frames
        kept.append(lp[:, context_frames:context_frames + chunk_frames][:, :, col_t].reshape(-1, len(cols)).cpu())
    probs = torch.cat(kept)
    wanted = int(round(len(audio) / fe.sr * fps))
    return probs[:wanted]


def align_call(fe, fid, log):
    import torchaudio.functional as taf
    rows = read_rows(RAW / 'conec_e21/ts' / f'{fid}.nlp')
    audio = read_call_audio(str(RAW / 'audio' / f'{fid}.wav'), fe.sr)
    audio_len = len(audio) / fe.sr
    n = len(rows)
    ts = [float(r[2]) if r[2].strip() else None for r in rows]
    te = [float(r[3]) if r[3].strip() else None for r in rows]
    ids = [[] if TAG_RE.match(r[0]) else fe.text_to_ids(r[0]) for r in rows]
    cols = sorted({i for x in ids for i in x} | {fe.blank})
    col_of = {c: k for k, c in enumerate(cols)}
    t0 = time.time()
    lp = call_log_probs(fe, audio, cols)
    t_lp = time.time() - t0
    fps = 1.0 / fe.shift
    T = lp.shape[0]
    blank = col_of[fe.blank]
    times, st = {}, dict(rows=n, untimed=sum(t is None for t in ts), runs=0, aligned_runs=0, aligned_tokens=0,
                         skipped_no_text=0, skipped_too_long=0, pin_dev_ms=[])
    i = 0
    while i < n:
        if ts[i] is not None:
            i += 1
            continue
        j = i
        while j < n and ts[j] is None:
            j += 1
        st['runs'] += 1
        a = i - 1 if i > 0 else None
        b = j if j < n else None
        run = list(range(i, j))
        natural = sum(0.055 * len(rows[k][0]) + 0.15 for k in run)
        if a is not None:
            w0 = ts[a] - PAD_S
        else:
            w0 = ts[b] - max(FREE_WINDOW_S, 2 * natural)
        if b is not None:
            w1 = (te[b] if te[b] is not None else ts[b] + 0.5) + PAD_S
        else:
            w1 = (te[a] if te[a] is not None else ts[a] + 0.5) + max(FREE_WINDOW_S, 2 * natural)
        f0, f1 = max(0, int(math.floor(max(0.0, w0) * fps))), min(T, int(math.ceil(min(audio_len, w1) * fps)))
        seq, owner = [], []  # token columns, and the row each one belongs to
        for k in ([a] if a is not None else []) + run + ([b] if b is not None else []):
            for tok in ids[k]:
                seq.append(col_of[tok])
                owner.append(k)
        if not any(k in run for k in owner):
            st['skipped_no_text'] += 1
            i = j
            continue
        repeats = sum(1 for x, y in zip(seq, seq[1:]) if x == y)
        if f1 - f0 < len(seq) + repeats:
            st['skipped_too_long'] += 1
            i = j
            continue
        used = sorted(set(seq) | {blank})
        remap = {c: k for k, c in enumerate(used)}
        sub = lp[f0:f1][:, used]
        labels, scores = taf.forced_align(sub[None], torch.tensor([[remap[c] for c in seq]], dtype=torch.int32),
                                          blank=remap[blank])
        spans = taf.merge_tokens(labels[0], scores[0].exp(), blank=remap[blank])
        assert len(spans) == len(seq)
        first, last = {}, {}
        for sp, k in zip(spans, owner):
            first.setdefault(k, sp.start)
            last[k] = sp.end
        for k in (a, b):  # how far the aligner puts the pins from ConEC's times
            if k is not None and k in first:
                st['pin_dev_ms'].append(abs((f0 + first[k]) / fps - ts[k]) * 1000)
        for k in run:
            if k in first:
                times[k] = [(f0 + first[k]) / fps, (f0 + last[k]) / fps]
                st['aligned_tokens'] += 1
        st['aligned_runs'] += 1
        i = j
    # extend spike ends, never past the next token's start
    starts = {k: (times[k][0] if k in times else ts[k]) for k in range(n) if k in times or ts[k] is not None}
    order = sorted(starts)
    nxt_start = {}
    for x, y in zip(order, order[1:]):
        nxt_start[x] = starts[y]
    for k, (s, e) in times.items():
        limit = nxt_start.get(k, audio_len)
        times[k] = [round(s, 3), round(max(s, min(e + END_EXT_S, max(limit, e))), 3)]
    pins = sorted(st.pop('pin_dev_ms'))
    st['pin_dev_ms_median'] = round(pins[len(pins) // 2], 1) if pins else None
    st['pin_dev_ms_p90'] = round(pins[int(0.9 * len(pins))], 1) if pins else None
    st['logprob_s'] = round(t_lp, 1)
    st['audio_s'] = round(audio_len, 1)
    return {'times': {str(k): v for k, v in sorted(times.items())}, 'stats': st}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--calls', nargs='*')
    ap.add_argument('--config', default='configs/owsm_ctc.yaml')
    args = ap.parse_args()
    log = get_logger()
    log.info('[code] %s', git_describe())
    calls = args.calls or sorted(p.stem for p in (RAW / 'conec_e21/ts').glob('*.nlp'))
    fe = OwsmCtc(load_config(args.config))
    OUT.mkdir(parents=True, exist_ok=True)
    tot = {}
    t0 = time.time()
    for k, fid in enumerate(calls, 1):
        res = align_call(fe, fid, log)
        path = OUT / f'{fid}.json'
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(res) + '\n')
        tmp.replace(path)
        log.info('[align] %d/%d %s %s', k, len(calls), fid, json.dumps(res['stats']))
        for key, v in res['stats'].items():
            if isinstance(v, int):
                tot[key] = tot.get(key, 0) + v
    log.info('[metrics] calls=%d %s wall_s=%.0f', len(calls), ' '.join(f'{k}={v}' for k, v in tot.items()),
             time.time() - t0)
    return 0


if __name__ == '__main__':
    sys.exit(main())
