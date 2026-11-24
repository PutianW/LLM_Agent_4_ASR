"""The agent's tools: their function definitions for vLLM tool calling, a client for the tool server, and fakes.

Contract (CLAUDE.md, Contracts): POST 127.0.0.1:8100/tool/<name> with JSON arguments returns
{ok, result, latency_s, gpu_s, cache_hit}. Every request also carries the segment's utt_id, so the server can find its
audio, h0 and word times. A tool's own `ok: false` answer is an outcome and goes back to the agent. A failed call
(connection refused, timeout, HTTP 5xx, 402 or 429) is an outage: ToolClient retries with backoff for up to 10 minutes
and then raises Outage, so that the runner exits without writing the segment and a resume redoes it.

FakeTools answers without the server (agent skeleton tests, CLAUDE.md task list): the ASR tools return stand-ins built
from the front-end record (an n-best alternative as Whisper's transcript, Δ = 0 for verify), and the knowledge tools
can run for real through kb/ (they need no service) or as fakes.
"""
import json
import time
import urllib.error
import urllib.request

TOOL_SERVER = 'http://127.0.0.1:8100'
OUTAGE_S = 600
RETRY_CODES = {402, 429, 500, 502, 503, 504}

_SPAN = {
    'w_start': {'type': 'integer', 'minimum': 0, 'description': 'first h0 word of the span (index)'},
    'w_end': {'type': 'integer', 'minimum': 0, 'description': 'one past the last h0 word of the span'},
}
_HINTS = {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 10,
          'description': 'words to prime the recognizer with (its output then is not evidence for these words)'}

TOOL_SCHEMAS = {
    'listen_full': {
        'description': 'Transcribe the whole segment again with a second recognizer (Whisper large-v3).',
        'parameters': {'type': 'object', 'properties': {'hints': _HINTS}},
    },
    'listen_span': {
        'description': 'Transcribe the audio of h0 words [w_start, w_end) with 0.5-1 s of context, with Whisper. '
                       'Output that looks like a hallucination is rejected.',
        'parameters': {'type': 'object', 'properties': {**_SPAN, 'hints': _HINTS}, 'required': ['w_start', 'w_end']},
    },
    'verify': {
        'description': 'Check an edit against the audio with the CTC model: delta is the log-likelihood of the '
                       'edited sentence minus that of h0 (positive: the audio prefers the edit), plus per-word scores.',
        'parameters': {'type': 'object', 'properties': {**_SPAN, 'replacement': {'type': 'string'}},
                       'required': ['w_start', 'w_end', 'replacement']},
    },
    'lookup_terms': {
        'description': "Find the entries of the call's context word list closest to h0 words [w_start, w_end) "
                       '(exact, fuzzy and phonetic matches).',
        'parameters': {'type': 'object', 'properties': _SPAN, 'required': ['w_start', 'w_end']},
    },
    'search_docs': {
        'description': "Search the call's documents (slides, press releases, participant names) for a query; "
                       'returns the top passages.',
        'parameters': {'type': 'object', 'properties': {'query': {'type': 'string'}}, 'required': ['query']},
    },
}
ASR_TOOLS = ('listen_full', 'listen_span', 'verify')
KB_TOOLS = ('lookup_terms', 'search_docs')


def openai_tools(names):
    """The `tools` argument of a chat completion for these tool names."""
    return [{'type': 'function', 'function': {'name': n, **TOOL_SCHEMAS[n]}} for n in names]


class Outage(RuntimeError):
    """A tool or model service did not answer for OUTAGE_S seconds."""


class ToolClient:
    def __init__(self, base=TOOL_SERVER, timeout=120.0, outage_s=OUTAGE_S, log=None):
        self.base, self.timeout, self.outage_s, self.log = base.rstrip('/'), timeout, outage_s, log
        self.retries = 0

    def call(self, name, utt_id, args):
        body = json.dumps({'utt_id': utt_id, **args}).encode()
        t0, wait = time.time(), 2.0
        while True:
            try:
                req = urllib.request.Request(f'{self.base}/tool/{name}', data=body,
                                             headers={'Content-Type': 'application/json'})
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return json.loads(resp.read())
            except urllib.error.HTTPError as e:
                if e.code not in RETRY_CODES:
                    return {'ok': False, 'result': {'error': f'HTTP {e.code}'}, 'latency_s': 0.0, 'gpu_s': 0.0,
                            'cache_hit': False}
                why = f'HTTP {e.code}'
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                why = type(e).__name__
            if time.time() - t0 > self.outage_s:
                raise Outage(f'tool server: {name} failed for {self.outage_s} s ({why})')
            self.retries += 1
            if self.log:
                self.log.warning('[retry] tool %s: %s; retrying in %.0f s', name, why, wait)
            time.sleep(wait)
            wait = min(wait * 2, 60.0)


class FakeTools:
    """Stand-in tool results for skeleton tests: no server, no GPU."""

    def __init__(self, fe_records, segments=None, real_kb=False):
        self.fe = fe_records          # utt_id -> front-end record
        self.seg = segments or {}     # utt_id -> manifest record (for the call id)
        self.real_kb = real_kb

    def call(self, name, utt_id, args):
        t0 = time.time()
        r = self.fe[utt_id]
        words = r['words']
        if name == 'listen_full':
            alt = r['nbest'][1]['text'] if len(r['nbest']) > 1 else r['h0']
            result = {'text': alt, 'hinted': bool(args.get('hints'))}
        elif name == 'listen_span':
            s, e = int(args.get('w_start', 0)), int(args.get('w_end', 0))
            result = {'text': ' '.join(words[max(0, s - 2):e + 2]), 'span': [s, e], 'hinted': bool(args.get('hints'))}
        elif name == 'verify':
            result = {'delta': 0.0, 'word_scores': [], 'note': 'fake'}
        elif name == 'lookup_terms':
            s, e = int(args.get('w_start', 0)), int(args.get('w_end', 0))
            if self.real_kb:
                from kb.lookup import WordList
                result = {'terms': WordList.for_call(r['call']).lookup(' '.join(words[s:e]))}
            else:
                result = {'terms': [{'term': w.lower().strip('.,?!'), 'match': 'exact', 'score': 1.0}
                                    for w in words[s:e]]}
        elif name == 'search_docs':
            if self.real_kb:
                from kb.rag import DocIndex
                result = {'passages': DocIndex.for_call(r['call']).search(str(args.get('query', '')))}
            else:
                result = {'passages': [{'text': 'fake passage about ' + str(args.get('query', '')), 'source': 'fake',
                                        'score': 0.5}]}
        else:
            return {'ok': False, 'result': {'error': f'unknown tool {name}'}, 'latency_s': 0.0, 'gpu_s': 0.0,
                    'cache_hit': False}
        return {'ok': True, 'result': result, 'latency_s': round(time.time() - t0, 4), 'gpu_s': 0.0, 'cache_hit': False}
