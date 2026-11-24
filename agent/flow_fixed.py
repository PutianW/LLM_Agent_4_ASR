"""E2 (a), the fixed pipeline (README, Experiments): the same tools and harness as the default agent, without ReAct.

For the 3 lowest-confidence spans of h0 (runs of words marked by theta or by n-best disagreement, ranked by their
lowest word confidence): lookup_terms on the span, search_docs with the span's text, and listen_span with the top 5
lookup entries as hints. Once per segment: listen_full (without hints; redecode_with_hints is not built). Then one LLM
decision over all of it (structured output, the agent's JSON contract with a short reasoning first, one repair
attempt), and the harness: README says (a) is "verified only by the harness's CTC check"; both checks are computed and
logged for every proposed edit as in every agent run, so (a) is scored with the CTC check alone and with the full
harness from the same run (eval/rescore.py).
"""
import json
import time

from agent.harness import decide
from agent.prompts import low_conf, nbest_diffs, segment_prompt, tool_message
from agent.schema import validate
from baselines.b1 import B1_SCHEMA

MAX_SPANS = 3
LOOKUP_HINTS = 5

SYSTEM = """You correct errors in names and domain terms (people, companies, products, places, financial terms) in \
the automatic transcript of one segment of a company's earnings call. You get the transcript h0 as numbered words (a \
word marked * has low confidence or the recognizer's alternatives disagree there), the recognizer's alternatives, and \
the results of tools already run for this segment: a second recognizer (Whisper) on the whole segment and on the \
uncertain spans, the closest words of the call's word list, and passages of the call's documents.

Only change words when these results support the new words; an alternative that merely differs from h0 is not enough. \
Never rewrite style, grammar, numbers or punctuation. Answer with JSON: {"reasoning": "...", "abstain": true, \
"edits": []} to keep h0 unchanged, or {"reasoning": "...", "abstain": false, "edits": [{"w_start": i, "w_end": j, \
"replacement": "...", "evidence": "..."}]} with at most 3 edits over h0's word indices (w_end exclusive; at most 4 \
words per replacement). Keep the reasoning short."""


def low_conf_spans(rec, theta, k=MAX_SPANS):
    """The k marked runs of h0 words with the lowest word confidence: [(w_start, w_end)], in h0 order."""
    words, conf = rec['words'], rec['word_conf']
    marks = sorted(low_conf(words, conf, nbest_diffs(words, rec['nbest']), theta))
    runs, cur = [], []
    for i in marks:
        if cur and i != cur[-1] + 1:
            runs.append(cur)
            cur = []
        cur.append(i)
    if cur:
        runs.append(cur)
    ranked = sorted(runs, key=lambda r: min(conf[i] for i in r))[:k]
    return sorted((r[0], r[-1] + 1) for r in ranked)


def run_segment(rec, llm, tools, cfg):
    t_start = time.time()
    uid, words = rec['utt_id'], rec['words']
    tool_log = []

    def call(name, args):
        res = tools.call(name, uid, args)
        tool_log.append({'name': name, 'args': args, 'ok': bool(res.get('ok')), 'result': res.get('result'),
                         'latency_s': res.get('latency_s', 0.0), 'gpu_s': res.get('gpu_s', 0.0),
                         'cache_hit': bool(res.get('cache_hit'))})
        return res

    lines = []
    for ws, we in low_conf_spans(rec, cfg['theta']):
        span = {'w_start': ws, 'w_end': we}
        text = ' '.join(words[ws:we])
        look = call('lookup_terms', span)
        terms = [t['term'] for t in (look.get('result') or {}).get('terms', [])] if look.get('ok') else []
        docs = call('search_docs', {'query': text})
        listen = call('listen_span', {**span, 'hints': terms[:LOOKUP_HINTS]} if terms else span)
        lines.append(f'Span [{ws}, {we}) "{text}":')
        lines.append(f'- lookup_terms: {tool_message(look.get("result"), 600)}')
        lines.append(f'- listen_span (hints: {", ".join(terms[:LOOKUP_HINTS]) or "none"}): '
                     f'{tool_message(listen.get("result"), 400)}')
        lines.append(f'- search_docs: {tool_message(docs.get("result"), 900)}')
    full = call('listen_full', {})
    lines.append(f'listen_full: {tool_message(full.get("result"), 1500)}')
    user = segment_prompt(rec, cfg['theta']) + '\n\nTool results:\n' + '\n'.join(lines)

    msgs = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}]
    tokens = {'prompt': 0, 'completion': 0}
    answer, problems = None, ['no answer']
    for attempt in range(2):
        resp = llm.chat(messages=msgs, temperature=0.0, max_tokens=cfg.get('max_final_tokens', 800),
                        response_format={'type': 'json_schema', 'json_schema': {'name': 'edits', 'schema': B1_SCHEMA}})
        if resp.usage is not None:
            tokens['prompt'] += resp.usage.prompt_tokens or 0
            tokens['completion'] += resp.usage.completion_tokens or 0
        raw = resp.choices[0].message.content or ''
        try:
            answer = json.loads(raw)
        except ValueError:
            answer = None
        if not isinstance(answer, dict):
            answer, problems = None, ['the answer is not a JSON object']
        else:
            _, problems = validate(answer, len(words), words)
        fatal = [x for x in problems if 'changes nothing' not in x]  # a no-op edit is dropped, not an invalid answer
        if answer is not None and not fatal:
            break
        if attempt == 1:  # README: invalid output gets one repair attempt, then the agent abstains
            answer = None
            break
        if attempt == 0:
            msgs += [{'role': 'assistant', 'content': raw},
                     {'role': 'user', 'content': 'That answer could not be used: ' + '; '.join(problems)
                      + '. Answer again with valid JSON as described, or abstain.'}]
    if not isinstance(answer, dict):
        answer = {'abstain': True, 'edits': []}

    def verify(edit):
        return tools.call('verify', uid, edit)

    final, kept, proposed, contract = decide(rec, answer, tool_log, verify, cfg)
    return {
        'utt_id': uid, 'hyp': ' '.join(final), 'h0': rec['h0'], 'edits': kept, 'abstain': not kept,
        'answer_abstained': bool(answer.get('abstain')), 'proposed': proposed, 'contract_problems': contract,
        'tool_calls': tool_log, 'n_tool_calls': len(tool_log), 'tokens': tokens, 'steps': 1,
        'latency_s': round(time.time() - t_start, 3),
    }
