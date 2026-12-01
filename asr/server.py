"""Tool server (README, System and Setup): the agent's ASR and knowledge tools over HTTP.

Start from the repo root, in the audio environment:
  python -I asr/server.py
Check: curl -s 127.0.0.1:8100/health

POST /tool/<name> with a JSON object {utt_id, ...arguments} returns {ok, result, latency_s, gpu_s, cache_hit}. A tool's
own failure (bad arguments, a rejected transcript) is `ok: false` with result {error}; it is an outcome, not an
outage. Spans index h0's words (the front end's `words`), half-open (README, System):
  listen_full {hints?}                  Whisper large-v3 transcript of the segment's audio [t0, t1]. Hint words (at
                                        most 10) go into Whisper's prompt; Whisper may then write them unheard, which
                                        is why a hinted call is no evidence for its own hints (the evidence rule).
  listen_span {w_start, w_end, hints?}  Whisper transcript of the audio of h0 words [w_start, w_end) with 0.75 s of
                                        context on each side, within the segment. Output that looks like a
                                        hallucination (empty, far more words than the audio can hold, a repeated
                                        phrase, a known caption phrase) is rejected. The result says which h0 words
                                        the cropped audio covers (`covers`, half-open), so that the harness can align
                                        the transcript to them.
  verify {w_start, w_end, replacement}  delta = CTC log-likelihood (OWSM-CTC, summed over all alignments) of h0 with
                                        the edit applied minus that of h0, both tokenized from text the same way;
                                        plus the CTC confidence of the replacement's words and of the replaced words.
  lookup_terms {w_start, w_end}         kb/lookup.py: the call's context-list entries closest to the span's words.
  search_docs {query}                   kb/rag.py: the top 3 passages of the call's documents.
Responses are cached per (tool, utt_id, arguments) for the server's lifetime; a cached answer reports the original
computation's latency and GPU time (and served_s), so a run's cost does not depend on which runs came before. A server
failure is HTTP 500 (clients retry it as an outage); verify keeps the best delta over the replacement's case
variants (as written, in h0's form, in h0's case pattern; case_variants below). GET /health returns {ok, models,
uptime_s, calls, cache, code}. The log has one line per call (tool, utt_id, ok, latency, GPU time); it never holds
transcripts, words, passages or hints.
The server runs the asr/ and kb/ code of the clone it started from: restart it after pulling a change to either.
"""
import argparse
import collections
import json
import logging
import re
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.runlib import ROOT, SPLITS, get_logger, git_describe, load_config, read_jsonl  # noqa: E402

WHISPER = 'openai/whisper-large-v3'
SPAN_CONTEXT_S = 0.75
MAX_HINTS = 10
MAX_HINT_CHARS = 300   # all hints together: Whisper's decoder holds 448 tokens, prompt included
MAX_REPLACEMENT_WORDS = 40  # the contract's limit (4) is checked by the agent's harness; E4's run without the
                            # contract CTC-checks the longer edits of a free-text answer
HALLUCINATION_PHRASES = ('thank you for watching', 'thanks for watching', 'subtitles by', 'please subscribe', '♪')
CACHE_SIZE = 200_000
LOGPROB_CACHE = 24
SENTENCE_PUNCT = re.compile(r'[.,;:?!]+$')

log = get_logger()


def fit(words, s, t, replacement):
    """The replacement in h0's form, so that case and punctuation do not count as changes (verify's CTC delta scores
    the cased, punctuated text; the metrics ignore both): a replacement word in lower case takes the capital of the h0
    word it replaces (the first span word when the counts differ), and the replacement takes the trailing sentence
    punctuation of the span's last word when it has none of its own. Insertions and deletions are left as they are."""
    rw = replacement.split()
    if not rw or s == t:
        return ' '.join(rw)
    span = words[s:t]
    out = []
    for i, w in enumerate(rw):
        ref = span[i] if len(rw) == len(span) else (span[0] if i == 0 else None)
        if ref and ref[:1].isupper() and w.islower():
            w = w[:1].upper() + w[1:]
        out.append(w)
    tail = SENTENCE_PUNCT.search(span[-1])
    if tail and not SENTENCE_PUNCT.search(out[-1]):
        out[-1] += tail.group(0)
    return ' '.join(out)


def case_variants(words, s, t, replacement):
    """The spellings of a replacement that differ only in case, each with h0's trailing punctuation: as written, as
    fit() writes it, and in the case pattern of the replaced words (each word lower-cased or capitalized like the h0 word
    it replaces, when the counts match). verify scores them all, since case is no acoustic evidence."""
    rw = replacement.split()
    out = [fit(words, s, t, replacement)]
    if rw and s < t:
        span = words[s:t]
        tail = SENTENCE_PUNCT.search(span[-1])
        punct = lambda ws: ws[:-1] + [ws[-1] + tail.group(0)] if tail and not SENTENCE_PUNCT.search(ws[-1]) else ws  # noqa: E731
        out.append(' '.join(punct(list(rw))))
        if len(rw) == len(span):
            pattern = [w[:1].upper() + w[1:] if h[:1].isupper() else w.lower() for w, h in zip(rw, span)]
            out.append(' '.join(punct(pattern)))
    else:
        out.append(' '.join(rw))
    return list(dict.fromkeys(out))


class ToolError(Exception):
    """A tool's own failure: reported as ok: false."""


class Registry:
    """Segments, front-end records and call audio, loaded on first use."""

    def __init__(self):
        self.segs = {}
        for split in SPLITS:
            for g in read_jsonl(ROOT / 'data' / 'earnings21' / f'{split}.jsonl'):
                self.segs[g['utt_id']] = {'call': g['call'], 't0': g['t0'], 't1': g['t1'], 'split': split}
        self.fe = {}
        self.fe_loaded = set()
        self.audio = collections.OrderedDict()
        self.lock = threading.Lock()

    def segment(self, utt_id):
        seg = self.segs.get(utt_id)
        if seg is None:
            raise ToolError('unknown utt_id')
        with self.lock:
            if seg['split'] not in self.fe_loaded:
                for r in read_jsonl(ROOT / 'cache' / 'frontend' / f"{seg['split']}.jsonl"):
                    self.fe[r['utt_id']] = {'words': r['words'], 'word_times': r['word_times'],
                                            'word_conf': r['word_conf'], 't0': r['t0'], 't1': r['t1']}
                self.fe_loaded.add(seg['split'])
        fe = self.fe.get(utt_id)
        if fe is None or (fe['t0'], fe['t1']) != (seg['t0'], seg['t1']):
            raise ToolError('no front-end record for this segment window')
        return seg, fe

    def call_audio(self, call, sr):
        from asr.frontend import read_call_audio
        with self.lock:
            if call in self.audio:
                self.audio.move_to_end(call)
                return self.audio[call]
        wav = read_call_audio(str(ROOT / 'data' / 'earnings21' / 'raw' / 'audio' / f'{call}.wav'), sr)
        with self.lock:
            self.audio[call] = wav
            while len(self.audio) > 6:
                self.audio.popitem(last=False)
        return wav

    def cut(self, seg, a, b, sr):
        wav = self.call_audio(seg['call'], sr)
        return wav[int(round(a * sr)):min(len(wav), int(round(b * sr)))]


class Models:
    def __init__(self, owsm_config):
        import torch
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        from asr.frontend import OwsmCtc
        t = time.time()
        self.owsm = OwsmCtc(load_config(owsm_config))
        log.info('[model] OWSM-CTC loaded in %.1f s', time.time() - t)
        t = time.time()
        self.wproc = WhisperProcessor.from_pretrained(WHISPER)
        self.whisper = WhisperForConditionalGeneration.from_pretrained(WHISPER, dtype=torch.float16).to('cuda').eval()
        log.info('[model] %s loaded in %.1f s (fp16)', WHISPER, time.time() - t)
        from kb.rag import embedder
        t = time.time()
        embedder()
        log.info('[model] bge-small loaded in %.1f s', time.time() - t)
        self.ctc_lock, self.whisper_lock, self.embed_lock = threading.Lock(), threading.Lock(), threading.Lock()
        self.lp_cache = collections.OrderedDict()

    def transcribe(self, audio, hints):
        """Whisper text of 16 kHz audio (up to 30 s) and the GPU seconds it took."""
        import torch
        feats = self.wproc(audio, sampling_rate=16000, return_tensors='pt').input_features.to('cuda', torch.float16)
        kw = {'language': 'en', 'task': 'transcribe'}
        if hints:
            ids = self.wproc.get_prompt_ids(', '.join(hints), return_tensors='np')
            kw['prompt_ids'] = torch.tensor(ids).to('cuda')
        kw['max_new_tokens'] = 440 - (len(kw['prompt_ids']) if hints else 0)
        with self.whisper_lock:
            t = time.time()
            with torch.inference_mode():
                out = self.whisper.generate(feats, **kw)
            torch.cuda.synchronize()
            gpu = time.time() - t
        return ' '.join(self.wproc.batch_decode(out, skip_special_tokens=True)[0].split()), gpu

    def log_probs(self, utt_id, audio):
        """OWSM-CTC log-probabilities of a segment (padded window), cached for verify."""
        with self.ctc_lock:
            if utt_id in self.lp_cache:
                self.lp_cache.move_to_end(utt_id)
                return self.lp_cache[utt_id], 0.0
            t = time.time()
            lp = self.owsm.log_probs(audio)
            import torch
            torch.cuda.synchronize()
            gpu = time.time() - t
            self.lp_cache[utt_id] = lp
            while len(self.lp_cache) > LOGPROB_CACHE:
                self.lp_cache.popitem(last=False)
            return lp, gpu


def _span(args, n, allow_empty=False):
    try:
        ws, we = int(args['w_start']), int(args['w_end'])
    except (KeyError, TypeError, ValueError):
        raise ToolError('w_start and w_end must be integers')
    if not (0 <= ws <= we <= n) or (ws == we and not allow_empty):
        raise ToolError(f'span [{ws}, {we}) is not inside the {n} words of h0' + ('' if allow_empty else ' or empty'))
    return ws, we


def _hints(args):
    hints = args.get('hints') or []
    if isinstance(hints, str):
        hints = [hints]
    if not isinstance(hints, list) or not all(isinstance(h, str) for h in hints):
        raise ToolError('hints must be a list of strings')
    hints = [' '.join(h.split()) for h in hints if h.strip()]
    if len(hints) > MAX_HINTS:
        raise ToolError(f'at most {MAX_HINTS} hints')
    if sum(len(h) for h in hints) > MAX_HINT_CHARS:
        raise ToolError(f'the hints are longer than {MAX_HINT_CHARS} characters in all')
    return hints


def looks_hallucinated(text, seconds):
    words = text.lower().split()
    if not words:
        return 'empty transcript'
    if len(words) > 5 * seconds + 3:
        return 'more words than the audio can hold'
    grams = collections.Counter(tuple(words[i:i + 3]) for i in range(len(words) - 2))
    if grams and max(grams.values()) >= 3:
        return 'a repeated phrase'
    joined = ' '.join(words)
    if any(p in joined for p in HALLUCINATION_PHRASES):
        return 'a caption phrase'
    return None


class Tools:
    def __init__(self, reg, models):
        self.reg, self.m = reg, models

    def listen_full(self, utt_id, args):
        seg, fe = self.reg.segment(utt_id)
        hints = _hints(args)
        text, gpu = self.m.transcribe(self.reg.cut(seg, seg['t0'], seg['t1'], 16000), hints)
        return {'text': text, 'hinted': bool(hints)}, gpu

    def listen_span(self, utt_id, args):
        seg, fe = self.reg.segment(utt_id)
        n = len(fe['words'])
        ws, we = _span(args, n, allow_empty=True)
        hints = _hints(args)
        times = fe['word_times']
        if ws < we:
            a, b = times[ws][0], times[we - 1][1]
        else:  # the gap before word ws
            a = times[ws - 1][1] if ws > 0 else seg['t0']
            b = times[ws][0] if ws < n else seg['t1']
        a, b = max(seg['t0'], a - SPAN_CONTEXT_S), min(seg['t1'], b + SPAN_CONTEXT_S)
        covers = [next((i for i in range(n) if times[i][1] > a), n), 0]
        covers[1] = max(covers[0], max((i + 1 for i in range(n) if times[i][0] <= b), default=0))
        covers = [min(covers[0], ws), max(covers[1], we)]  # a word clamped to the window edge still counts
        text, gpu = self.m.transcribe(self.reg.cut(seg, a, b, 16000), hints)
        why = looks_hallucinated(text, b - a)
        if why:
            raise ToolError(f'transcript rejected: {why}')
        return {'text': text, 'span': [ws, we], 'span_words': ' '.join(fe['words'][ws:we]), 'covers': covers,
                't': [round(a, 2), round(b, 2)], 'hinted': bool(hints)}, gpu

    def verify(self, utt_id, args):
        seg, fe = self.reg.segment(utt_id)
        words = fe['words']
        ws, we = _span(args, len(words), allow_empty=True)
        rep = args.get('replacement', '')
        if not isinstance(rep, str) or len(rep.split()) > MAX_REPLACEMENT_WORDS:
            raise ToolError(f'replacement must be a string of at most {MAX_REPLACEMENT_WORDS} words')
        lp, gpu = self.m.log_probs(utt_id, self.reg.cut(seg, seg['t0'], seg['t1'], self.m.owsm.sr))
        owsm = self.m.owsm
        ids_h0 = owsm.text_to_ids(' '.join(words))
        import torch
        with self.m.ctc_lock, torch.inference_mode():
            t = time.time()
            lp_h0 = owsm.ctc_logp(lp, ids_h0)
            # case is not acoustic evidence: score the replacement as written, in h0's form and in h0's case pattern
            # (with h0's punctuation) and keep the best; the harness applies the agent's own text
            best = None
            for variant in case_variants(words, ws, we, rep):
                ids = owsm.text_to_ids(' '.join(words[:ws] + variant.split() + words[we:]))
                v = owsm.ctc_logp(lp, ids)
                if v is not None and (best is None or v > best[0]):
                    best = (v, variant, ids)
            lp_ed, rep, ids_ed = best if best else (None, rep, owsm.text_to_ids(' '.join(words[:ws] + rep.split() + words[we:])))
            rep_words = rep.split()
            edited = words[:ws] + rep_words + words[we:]
            new_conf = None
            if rep_words and lp_ed is not None:
                grouped = owsm.words(ids_ed)
                if len(grouped) == len(edited):
                    spans = owsm.align(lp, ids_ed)
                    new_conf = []
                    for i in range(ws, ws + len(rep_words)):
                        pos = grouped[i][1]  # the front end's word confidence: edge punctuation tokens left out
                        core = [k for j, k in enumerate(pos) if any(ch.isalnum() for ch in owsm.token_list[ids_ed[k]])
                                or 0 < j < len(pos) - 1] or pos
                        new_conf.append(round(min(spans[k][2] for k in core), 4))
            gpu += time.time() - t
        delta = None if lp_h0 is None or lp_ed is None else round(lp_ed - lp_h0, 3)
        out = {'delta': delta, 'replaces': ' '.join(words[ws:we]), 'scored_replacement': rep,
               'logp_h0': None if lp_h0 is None else round(lp_h0, 3),
               'logp_edit': None if lp_ed is None else round(lp_ed, 3), 'new_word_conf': new_conf,
               'old_word_conf': fe['word_conf'][ws:we]}
        if len(rep_words) < we - ws:  # the agent sees that its edit deletes h0 words (often a span one word too wide)
            out['note'] = (f'this edit replaces {we - ws} h0 words with {len(rep_words)}: the h0 words of the span '
                           'that the replacement leaves out are deleted')
        return out, gpu

    def lookup_terms(self, utt_id, args):
        from kb.lookup import WordList
        seg, fe = self.reg.segment(utt_id)
        ws, we = _span(args, len(fe['words']))
        return {'terms': WordList.for_call(seg['call']).lookup(' '.join(fe['words'][ws:we]), k=8),
                'span_words': ' '.join(fe['words'][ws:we])}, 0.0

    def search_docs(self, utt_id, args):
        from kb.rag import DocIndex
        seg, _ = self.reg.segment(utt_id)
        query = args.get('query')
        if not isinstance(query, str) or not query.strip():
            raise ToolError('query must be a non-empty string')
        with self.m.embed_lock:
            t = time.time()
            passages = DocIndex.for_call(seg['call']).search(query[:500], k=3)
            gpu = time.time() - t
        return {'passages': passages}, gpu


def build_app(tools):
    from fastapi import FastAPI, Request
    app = FastAPI(title='P10 tool server')
    names = ('listen_full', 'listen_span', 'verify', 'lookup_terms', 'search_docs')
    cache, cache_lock = collections.OrderedDict(), threading.Lock()
    calls = collections.Counter()
    started = time.time()
    code = git_describe()

    @app.get('/health')
    def health():
        return {'ok': True, 'models': {'asr': 'espnet/owsm_ctc_v4_1B', 'listen': WHISPER, 'rag': 'BAAI/bge-small-en-v1.5'},
                'tools': list(names), 'uptime_s': round(time.time() - started, 1), 'calls': dict(calls),
                'cache': len(cache), 'code': code}

    @app.post('/tool/{name}')
    def tool(name: str, body: dict):
        t = time.time()
        utt_id = str(body.get('utt_id', ''))
        args = {k: v for k, v in body.items() if k != 'utt_id'}
        if name not in names:
            return {'ok': False, 'result': {'error': f'unknown tool {name}'}, 'latency_s': 0.0, 'gpu_s': 0.0,
                    'cache_hit': False}
        key = (name, utt_id, json.dumps(args, sort_keys=True))
        with cache_lock:
            hit = cache.get(key)
            if hit is not None:
                cache.move_to_end(key)
        if hit is not None:  # the cost reported is the original computation's, so it does not depend on run order
            with cache_lock:
                calls[name + ':cached'] += 1
            log.info('[call] %s utt=%s ok=%d cached', name, utt_id, int(hit['ok']))
            return {**hit, 'served_s': round(time.time() - t, 4), 'cache_hit': True}
        gpu = 0.0
        try:
            result, gpu = getattr(tools, name)(utt_id, args)
            resp = {'ok': True, 'result': result}
        except ToolError as e:
            resp = {'ok': False, 'result': {'error': str(e)}}
        except Exception as e:  # noqa: BLE001 - a server failure: HTTP 500, so that clients retry it (an outage)
            from fastapi.responses import JSONResponse
            log.error('[error] %s utt=%s %s', name, utt_id, type(e).__name__)
            with cache_lock:
                calls[name + ':error'] += 1
            return JSONResponse(status_code=500, content={'ok': False, 'result': {
                'error': f'internal error ({type(e).__name__})'}, 'latency_s': round(time.time() - t, 4),
                'gpu_s': round(gpu, 4), 'cache_hit': False})
        lat = time.time() - t
        resp = {**resp, 'latency_s': round(lat, 4), 'gpu_s': round(gpu, 4)}
        with cache_lock:
            cache[key] = resp
            while len(cache) > CACHE_SIZE:
                cache.popitem(last=False)
            calls[name] += 1
        log.info('[call] %s utt=%s ok=%d lat=%.3f gpu=%.3f', name, utt_id, int(resp['ok']), lat, gpu)
        return {**resp, 'cache_hit': False}

    return app


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--port', type=int, default=8100)
    ap.add_argument('--config', default=str(ROOT / 'configs' / 'owsm_ctc.yaml'))
    args = ap.parse_args()
    log.info('[code] %s', git_describe())
    t = time.time()
    reg = Registry()
    models = Models(args.config)
    log.info('[start] %d segments known; models loaded in %.1f s; serving on %s:%d', len(reg.segs), time.time() - t,
             args.host, args.port)
    import uvicorn
    uvicorn.run(build_app(Tools(reg, models)), host=args.host, port=args.port, log_config=None, access_log=False)
    return 0


if __name__ == '__main__':
    sys.exit(main())
