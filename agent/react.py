"""The default agent flow, E2 (b): ReAct over vLLM's OpenAI-compatible API (Qwen2.5-7B-Instruct, hermes tool calls).

run_segment(rec, llm, tools, cfg) runs one segment: the model calls tools step by step (at most cfg['budget'] calls;
a repeated call is answered from the segment's cache), then a final call with vLLM structured output (FINAL_SCHEMA)
gives at most 3 edits or an abstention; an unusable answer gets one repair attempt, then the agent abstains. The
harness (agent/harness.py) checks every proposed edit and keeps those that pass. The record follows CLAUDE.md's Run
outputs; it holds prompts' results and tool results, so it belongs in exp/<run_id>/outputs.jsonl only.

A failed call to vLLM (connection refused, timeout, HTTP 5xx, 402 or 429) is an outage: LLM.chat retries with backoff
for up to 10 minutes, then raises tools.Outage, and the runner exits without writing the segment.
"""
import json
import time

from agent.harness import decide
from agent.prompts import (FINAL, FINAL_SENTENCE, FINAL_V2, FINAL_V3, REPAIR, SYSTEM_V0, segment_prompt,
                           system_prompt, tool_message)
from agent.schema import FINAL_SCHEMA, FINAL_SCHEMA_V3, edits_from_sentence, from_inclusive, sentence_of, validate
from agent.tools import OUTAGE_S, Outage, openai_tools, inclusive_view, to_exclusive

LLM_URL = 'http://127.0.0.1:8000/v1'
LLM_MODEL = 'Qwen/Qwen2.5-7B-Instruct'


class LLM:
    def __init__(self, base_url=LLM_URL, model=LLM_MODEL, outage_s=OUTAGE_S, log=None):
        from openai import OpenAI
        self.client = OpenAI(base_url=base_url, api_key='EMPTY', timeout=180.0, max_retries=0)
        self.model, self.outage_s, self.log = model, outage_s, log
        self.retries = 0

    def chat(self, **kw):
        import openai
        t0, wait = time.time(), 2.0
        while True:
            try:
                return self.client.chat.completions.create(model=self.model, **kw)
            except (openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError,
                    openai.RateLimitError) as e:
                why = type(e).__name__
            except openai.APIStatusError as e:
                if e.status_code not in (402, 429) and e.status_code < 500:
                    raise
                why = f'HTTP {e.status_code}'
            if time.time() - t0 > self.outage_s:
                raise Outage(f'vLLM failed for {self.outage_s} s ({why})')
            self.retries += 1
            if self.log:
                self.log.warning('[retry] vLLM: %s; retrying in %.0f s', why, wait)
            time.sleep(wait)
            wait = min(wait * 2, 60.0)


def _usage(tokens, resp):
    if resp.usage is not None:
        tokens['prompt'] += resp.usage.prompt_tokens or 0
        tokens['completion'] += resp.usage.completion_tokens or 0


def run_segment(rec, llm, tools, cfg):
    t_start = time.time()
    uid, words = rec['utt_id'], rec['words']
    version = cfg.get('prompt', 'v1')
    system = (SYSTEM_V0.format(budget=cfg['budget']) if version == 'v0'
              else system_prompt(cfg['tools'], cfg['budget'], version))
    inclusive = version == 'v3'  # the agent sees and gives spans as first and last word; the rest is [w_start, w_end)
    msgs = [{'role': 'system', 'content': system},
            {'role': 'user', 'content': segment_prompt(rec, cfg['theta'], inclusive=inclusive)}]
    tool_defs = openai_tools(cfg['tools'], inclusive=inclusive) if cfg['tools'] else None
    tool_log, cache, tokens, n_calls, steps = [], {}, {'prompt': 0, 'completion': 0}, 0, 0
    while tool_defs and steps < cfg['budget'] + 2:
        steps += 1
        resp = llm.chat(messages=msgs, tools=tool_defs, tool_choice='auto', temperature=0.0,
                        max_tokens=cfg.get('max_step_tokens', 512))
        _usage(tokens, resp)
        m = resp.choices[0].message
        msgs.append(m.model_dump(exclude_none=True))
        if not m.tool_calls:
            break
        for tc in m.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or '{}')
                if not isinstance(args, dict):
                    raise ValueError('arguments are not an object')
                if inclusive:
                    args = to_exclusive(args)
            except ValueError as e:
                args, res = None, {'ok': False, 'result': {'error': f'bad arguments: {e}'}, 'latency_s': 0.0,
                                   'gpu_s': 0.0, 'cache_hit': False}
            if args is not None:
                key = (name, json.dumps(args, sort_keys=True))
                if name not in cfg['tools']:
                    res = {'ok': False, 'result': {'error': f'no tool {name}'}, 'latency_s': 0.0, 'gpu_s': 0.0,
                           'cache_hit': False}
                elif key in cache:
                    res = {**cache[key], 'cache_hit': True}
                elif n_calls >= cfg['budget']:
                    res = {'ok': False, 'result': {'error': 'the tool budget is used up; give your final answer'},
                           'latency_s': 0.0, 'gpu_s': 0.0, 'cache_hit': False}
                else:
                    res = tools.call(name, uid, args)
                    cache[key] = res
                    n_calls += 1
            tool_log.append({'name': name, 'args': args, 'ok': bool(res.get('ok')), 'result': res.get('result'),
                             'latency_s': res.get('latency_s', 0.0), 'gpu_s': res.get('gpu_s', 0.0),
                             'cache_hit': bool(res.get('cache_hit'))})
            shown = inclusive_view(res.get('result')) if inclusive else res.get('result')
            msgs.append({'role': 'tool', 'tool_call_id': tc.id, 'content': tool_message(shown)})
        if n_calls >= cfg['budget']:
            break
    answer, problems, raw = None, ['no answer'], None
    if not cfg.get('output_contract', True):  # E4: a full sentence, aligned to h0; no schema, no repair
        msgs.append({'role': 'user', 'content': FINAL_SENTENCE})
        resp = llm.chat(messages=msgs, temperature=0.0, max_tokens=cfg.get('max_sentence_tokens', 800))
        _usage(tokens, resp)
        sentence = sentence_of(resp.choices[0].message.content or '', words)
        eds = edits_from_sentence(words, sentence)
        answer, problems = {'abstain': not eds, 'edits': eds, 'sentence': sentence}, []
    # final answer: structured output, one repair attempt
    else:
        msgs.append({'role': 'user', 'content': {'v2': FINAL_V2, 'v3': FINAL_V3}.get(version, FINAL)})
    for attempt in range(2 if answer is None else 0):
        resp = llm.chat(messages=msgs, temperature=0.0, max_tokens=cfg.get('max_final_tokens', 400),
                        response_format={'type': 'json_schema', 'json_schema': {
                            'name': 'edits', 'schema': FINAL_SCHEMA_V3 if inclusive else FINAL_SCHEMA}})
        _usage(tokens, resp)
        raw = resp.choices[0].message.content or ''
        try:
            answer = json.loads(raw)
        except ValueError:
            answer = None
        if inclusive:
            answer = from_inclusive(answer)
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
            msgs.append({'role': 'assistant', 'content': raw})
            msgs.append({'role': 'user', 'content': REPAIR.format(problems='; '.join(problems))})
    if answer is None:
        answer = {'abstain': True, 'edits': []}

    def verify(edit):
        key = ('verify', json.dumps(edit, sort_keys=True))
        if key not in cache:
            cache[key] = tools.call('verify', uid, edit)
        return cache[key]

    final, kept, proposed, contract = decide(rec, answer, tool_log, verify, cfg)
    return {
        'utt_id': uid, 'hyp': ' '.join(final), 'h0': rec['h0'], 'edits': kept,
        'abstain': not kept, 'answer_abstained': bool(answer.get('abstain')), 'proposed': proposed,
        'contract_problems': contract if contract else problems if problems != ['no answer'] else [],
        'tool_calls': tool_log, 'n_tool_calls': n_calls, 'tokens': tokens, 'steps': steps,
        'latency_s': round(time.time() - t_start, 3),
        **({'sentence': answer['sentence']} if 'sentence' in answer else {}),  # E4 without the output contract
    }
