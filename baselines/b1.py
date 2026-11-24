"""LLM-only baselines (README, Baselines): B1-Q (Qwen2.5-7B-Instruct through vLLM) and B1-F (gemini-3.8-flash).

Both get the same single prompt per segment: h0 as numbered words with confidence marks (theta) and the 5-best list
as differences from h0 (the agent's segment prompt), plus the call's context word list (words only, comma-separated;
ConEC's list, 104-2,252 words). No audio, no tools. The answer follows the agent's JSON contract (at most 3 edits of at
most 4 words over h0's word indices, or abstain), with an optional short `reasoning` first so that a one-shot model can
reason before it answers; it is validated like the agent's (agent/schema.py), and the valid edits are kept without the
evidence rule or the CTC check (README, What each system sees).

B1-F calls the model named in the config, gemini-3.8-flash, and no other: an error is never answered by switching
models. A failed call (connection, timeout, HTTP 5xx, 402 or 429) is an outage: retried with backoff for up to 10
minutes, then tools.Outage stops the run without writing the segment (CLAUDE.md, Resumable runners). Every record holds
its token counts and its API cost in US dollars, priced from the config.
"""
import json
import os
import time
from pathlib import Path

from agent.prompts import segment_prompt
from agent.schema import FINAL_SCHEMA, apply, validate
from agent.tools import OUTAGE_S, Outage

ROOT = Path(__file__).resolve().parent.parent
CONTEXTS = ROOT / 'data' / 'earnings21' / 'raw' / 'conec_e21' / 'contexts'

SYSTEM = """You correct errors in names and domain terms (people, companies, products, places, financial terms) in \
the automatic transcript of one segment of a company's earnings call. You get the transcript h0 as numbered words (a \
word marked * has low confidence or the recognizer's alternatives disagree there), the recognizer's alternatives, and \
a list of words from this call's documents (names and terms; it also contains distractors).

Only change words that are wrong names or terms and that you can correct from the alternatives or the word list. \
Never rewrite style, grammar, numbers or punctuation. Answer with JSON: {"reasoning": "...", "abstain": true, \
"edits": []} to keep h0 unchanged, or {"reasoning": "...", "abstain": false, "edits": [{"w_start": i, "w_end": j, \
"replacement": "..."}]} with at most 3 edits. w_start/w_end index h0's words (w_end exclusive); w_start == w_end \
inserts; an empty replacement deletes; a replacement has at most 4 words. Keep the reasoning short."""

B1_SCHEMA = {
    'type': 'object',
    'properties': {'reasoning': {'type': 'string', 'maxLength': 1200}, **FINAL_SCHEMA['properties']},
    'required': FINAL_SCHEMA['required'],
}


def word_list(call):
    with open(CONTEXTS / f'{call}.txt', encoding='utf-8') as f:
        return [line.split()[0] for line in f if line.strip()]


def prompt(rec, theta):
    return (segment_prompt(rec, theta) + '\n\nWords from this call\'s documents (they include distractors):\n'
            + ', '.join(word_list(rec['call'])))


def finish(rec, raw, tokens, t_start, usd=None, problems_extra=None):
    """The run record from the model's raw answer: valid edits kept, no evidence rule, no CTC check."""
    try:
        answer = json.loads(raw)
    except (ValueError, TypeError):
        answer = None
    if not isinstance(answer, dict):
        edits, problems = [], ['the answer is not a JSON object']
    else:
        edits, problems = validate(answer, len(rec['words']), rec['words'])
    kept = [{k: e[k] for k in ('w_start', 'w_end', 'replacement')} for e in edits]
    out = {'utt_id': rec['utt_id'], 'hyp': ' '.join(apply(rec['words'], kept)), 'h0': rec['h0'], 'edits': kept,
           'abstain': not kept, 'answer_abstained': bool(isinstance(answer, dict) and answer.get('abstain')),
           'proposed': [{**e, 'kept': True} for e in edits], 'contract_problems': problems + (problems_extra or []),
           'tool_calls': [], 'tokens': tokens, 'latency_s': round(time.time() - t_start, 3)}
    if usd is not None:
        out['api_usd'] = round(usd, 6)
    return out


def run_b1q(rec, llm, cfg):
    """One segment with Qwen through vLLM (structured output)."""
    t0 = time.time()
    resp = llm.chat(messages=[{'role': 'system', 'content': SYSTEM},
                              {'role': 'user', 'content': prompt(rec, cfg['theta'])}],
                    temperature=0.0, max_tokens=cfg.get('max_tokens', 800),
                    response_format={'type': 'json_schema', 'json_schema': {'name': 'edits', 'schema': B1_SCHEMA}})
    u = resp.usage
    tokens = {'prompt': u.prompt_tokens if u else 0, 'completion': u.completion_tokens if u else 0}
    return finish(rec, resp.choices[0].message.content, tokens, t0)


class Gemini:
    """gemini-3.8-flash through google-genai; the key comes from the environment or the clone's .env."""

    RETRY_CODES = {402, 429, 500, 502, 503, 504}

    def __init__(self, cfg, log=None):
        from google import genai
        from google.genai import types
        key = os.environ.get('GEMINI_API_KEY') or self._key_from_env_file()
        if not key:
            raise RuntimeError('GEMINI_API_KEY is not set')
        # without a timeout a stalled connection would hang the run; the SDK itself makes one attempt
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=120_000))
        self.cfg, self.log, self.retries = cfg['gemini'], log, 0

    @staticmethod
    def _key_from_env_file():
        path = ROOT / '.env'
        if not path.exists():
            return None
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip().startswith('GEMINI_API_KEY='):
                return line.split('=', 1)[1].strip().strip('"').strip("'")
        return None

    def generate(self, text, max_tokens):
        from google.genai import errors, types
        g = self.cfg
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM, temperature=0.0, max_output_tokens=max_tokens,
            response_mime_type='application/json', response_json_schema=B1_SCHEMA,
            thinking_config=types.ThinkingConfig(thinking_budget=g['thinking_budget']))
        t0, wait = time.time(), 2.0
        while True:
            try:
                return self.client.models.generate_content(model=g['model'], contents=text, config=config)
            except errors.APIError as e:
                if e.code not in self.RETRY_CODES:
                    raise
                why = f'HTTP {e.code}'
            except Exception as e:  # noqa: BLE001 - google-genai sends through httpx2 and does not wrap its errors
                if not _transport_error(e):
                    raise
                why = type(e).__name__
            if time.time() - t0 > OUTAGE_S:
                raise Outage(f'Gemini failed for {OUTAGE_S} s ({why})')
            self.retries += 1
            if self.log:
                self.log.warning('[retry] Gemini: %s; retrying in %.0f s', why, wait)
            time.sleep(wait)
            wait = min(wait * 2, 60.0)

    def cost(self, tokens):
        g = self.cfg
        return (tokens['prompt'] * g['usd_per_m_input'] + (tokens['completion'] + tokens['thoughts'])
                * g['usd_per_m_output']) / 1e6


def _transport_error(e):
    """Connection refused or reset, DNS failure, timeouts: the httpx2 / httpx transport errors and the OS ones."""
    for name in ('httpx2', 'httpx'):
        try:
            mod = __import__(name)
        except ImportError:
            continue
        if isinstance(e, mod.TransportError):
            return True
    return isinstance(e, (ConnectionError, TimeoutError))


def run_b1f(rec, gem, cfg):
    """One segment with gemini-3.8-flash (JSON output with the same schema)."""
    t0 = time.time()
    resp = gem.generate(prompt(rec, cfg['theta']), cfg.get('max_tokens', 2048))
    u = resp.usage_metadata
    tokens = {'prompt': (u.prompt_token_count or 0) if u else 0,
              'completion': (u.candidates_token_count or 0) if u else 0,
              'thoughts': (u.thoughts_token_count or 0) if u else 0}
    extra = []
    try:
        raw = resp.text
    except (ValueError, AttributeError):
        raw = None
    if raw is None:
        reason = resp.candidates[0].finish_reason if getattr(resp, 'candidates', None) else 'no candidates'
        extra.append(f'no text (finish reason {reason})')
    return finish(rec, raw, tokens, t0, usd=gem.cost(tokens), problems_extra=extra)
