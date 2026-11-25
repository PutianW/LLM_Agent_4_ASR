"""The numbers behind the report's tables and figures, from the frozen test runs (README, Experiments E1-E4).

Writes results/tables/:
  main_eval10.{md,csv}, main_testB.{md,csv}  one row per system: core entity accuracy and WER with 95% bootstrap
                                             intervals over calls, entity WER, harm (entities fixed / broken, segments
                                             better / worse, harmful edit rate, entity break rate)
  entity_types.{md,csv}                      accuracy by entity type and for the separately scored terms
  behaviour_cost.{md,csv}                    tool calls, tokens, latency, wall time, tool-server GPU time, API cost
  figures_data.json                          everything analysis/plot_figures.py draws
Variants without runs of their own (E2 (a) with the full harness; E4 without the evidence rule, the CTC check or both)
are rebuilt from the logged per-edit checks at the run's tau (analysis/eval_table.py). Scores only, no text.
Usage: python -I analysis/figures_data.py
"""
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis.eval_table import frozen  # noqa: E402
from analysis.stats import outputs_of, per_system  # noqa: E402
from eval import metrics as M  # noqa: E402
from scripts.runlib import manifest, read_jsonl  # noqa: E402

B = 10000
V3, FX = '20261125-0341_agent_eval10_agent_v3', '20261125-0357_agent_eval10_agent_fixed'
# (key, label, experiment, run_id, variant)
SYSTEMS = {
    'eval10': [
        ('b0', 'B0', 'E1', '20261125-0340_b0_eval10_b0', ''),
        ('b1q', 'B1-Q', 'E1', '20261125-0343_b1q_eval10_b1q', ''),
        ('b1f', 'B1-F', 'E1', '20261125-0342_b1f_eval10_b1f', ''),
        ('agent', 'Agent (ReAct v3, full harness)', 'E1', V3, ''),
        ('e2a_ctc', 'E2 (a) fixed pipeline, CTC check only', 'E2', FX, ''),
        ('e2a_full', 'E2 (a) fixed pipeline, full harness', 'E2', FX, 'full'),
        ('e3_none', 'E3 no tools', 'E3', '20261125-0546_agent_eval10_agent_e3_none', ''),
        ('e3_asr', 'E3 ASR tools only', 'E3', '20261125-0543_agent_eval10_agent_e3_asr', ''),
        ('e3_kb', 'E3 knowledge tools only', 'E3', '20261125-0545_agent_eval10_agent_e3_kb', ''),
        ('e4_noev', 'E4 without the evidence rule', 'E4', V3, 'noev'),
        ('e4_noctc', 'E4 without the CTC check', 'E4', V3, 'noctc'),
        ('e4_none', 'E4 without both checks', 'E4', V3, 'none'),
        ('e4_nocontract', 'E4 without the output contract', 'E4', '20261125-0401_agent_eval10_agent_e4_nocontract', ''),
    ],
    'testB': [
        ('b0', 'B0', 'E1', '20261125-0637_b0_testB_b0', ''),
        ('b1q', 'B1-Q', 'E1', '20261125-0641_b1q_testB_b1q', ''),
        ('b1f', 'B1-F', 'E1', '20261125-0639_b1f_testB_b1f', ''),
        ('agent', 'Agent (ReAct v3, full harness)', 'E1', '20261125-0638_agent_testB_agent_v3', ''),
    ],
}
QUEUE_HOURS = {'eval10': ('03:40:14', '06:37:05'), 'testB': ('06:37:38', '09:07:48')}  # the queues' first and last lines


def ci(calls, num, den, seed=0):
    """Pooled ratio sum(num) / sum(den) and its 95% percentile interval over call resamples."""
    keys = sorted(calls)
    rng, K, xs = random.Random(seed), len(keys), []
    for _ in range(B):
        smp = [keys[rng.randrange(K)] for _ in range(K)]
        d = sum(calls[k][den] for k in smp)
        xs.append(sum(calls[k][num] for k in smp) / d if d else 0.0)
    xs.sort()
    point = sum(v[num] for v in calls.values()) / sum(v[den] for v in calls.values())
    return point, xs[int(.025 * B)], xs[int(.975 * B) - 1]


def tool_gpu_s(run_id):
    """Tool-server GPU seconds of a run: the computed (not cached) tool calls' gpu_s."""
    return sum(t.get('gpu_s') or 0 for o in read_jsonl(ROOT / 'exp' / run_id / 'outputs.jsonl')
               for t in o.get('tool_calls', []) if not t.get('cache_hit'))


def pct(x):
    return '-' if x is None else f'{100 * x:.2f}'


def write_table(name, header, rows, notes=()):
    out = ROOT / 'results' / 'tables'
    out.mkdir(parents=True, exist_ok=True)
    with open(out / f'{name}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    md = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    md += ['| ' + ' | '.join(str(x) for x in r) + ' |' for r in rows]
    md += [''] + [f'- {n}' for n in notes] if notes else []
    (out / f'{name}.md').write_text('\n'.join(md) + '\n', encoding='utf-8')


def main():
    if not frozen():
        print('freeze-v1 does not exist: no test scores', file=sys.stderr)
        return 2
    data = {'bootstrap': {'resamples': B, 'seed': 0, 'unit': 'call'}, 'splits': {}}
    types = ['PERSON', 'ORG', 'GPE', 'LOC', 'PRODUCT']
    type_rows, cost_rows = [], []
    for split, systems in SYSTEMS.items():
        segs = manifest(split)
        rows, out = [], []
        n_type = {}
        for key, label, exp, run_id, variant in systems:
            outs = outputs_of(run_id, variant)
            s = M.score_run(segs, outs)
            _, calls = per_system(segs, outs)
            acc, alo, ahi = ci(calls, 0, 1)
            wer, wlo, whi = ci(calls, 2, 3)
            e, h, b = s['entity_acc'], s['harm'], s['behaviour']
            m = json.loads((ROOT / 'results' / run_id / 'metrics.json').read_text())
            c = m['counts']
            rec = {'key': key, 'label': label, 'experiment': exp, 'run_id': run_id, 'variant': variant,
                   'n_entities': e['n'], 'correct': e['correct'], 'acc': acc, 'acc_ci': [alo, ahi],
                   'wer': wer, 'wer_ci': [wlo, whi], 'entity_wer': s['entity_wer']['wer'],
                   'fixed': h['entities_fixed'], 'broken': h['entities_broken'],
                   'better': h['segments_better'], 'worse': h['segments_worse'],
                   'harmful_edit_rate': h.get('harmful_edit_rate'), 'worse_share': h.get('worse_share'),
                   'entity_break_rate': h.get('entity_break_rate'),
                   'by_type': {t: s['entity_acc_by_type'].get(t, {}).get('acc') for t in types},
                   'by_type_counts': {t: [s['entity_acc_by_type'].get(t, {}).get('correct', 0),
                                          s['entity_acc_by_type'].get(t, {}).get('n', 0)] for t in types},
                   'h0_correct': e['h0_correct'],
                   'separately_scored': {k: v.get('acc') for k, v in s.get('separately_scored', {}).items()},
                   'tool_calls_per_seg': b['tool_calls_per_seg'], 'prompt_tokens_per_seg': b['prompt_tokens_per_seg'],
                   'completion_tokens_per_seg': b['completion_tokens_per_seg'],
                   'latency_s_per_seg': b['latency_s_per_seg'], 'edited_segments': b['edited_segments'],
                   'thought_tokens': c.get('thought_tokens', 0), 'wall_h': c['wall_s'] / 3600,
                   'tool_gpu_h': tool_gpu_s(run_id) / 3600, 'api_usd': c.get('api_usd', 0.0)}
            out.append(rec)
            rows.append([exp, label, run_id + (f' ({variant})' if variant else ''),
                         f"{pct(acc)} [{pct(alo)}, {pct(ahi)}]", e['correct'], f"{pct(wer)} [{pct(wlo)}, {pct(whi)}]",
                         pct(rec['entity_wer']), f"{rec['fixed']} / {rec['broken']}", f"{rec['better']} / {rec['worse']}",
                         pct(rec['harmful_edit_rate']), pct(rec['entity_break_rate'])])
            if not n_type:
                n_type = {t: s['entity_acc_by_type'].get(t, {}).get('n', 0) for t in types}
                n_type.update({k: v.get('n', 0) for k, v in s.get('separately_scored', {}).items()})
                type_rows.append([split, 'n (entities)'] + [n_type[t] for t in types]
                                 + [n_type.get('fin', 0), n_type.get('quarter', 0)])
            type_rows.append([split, label] + [pct(rec['by_type'][t]) for t in types]
                             + [pct(rec['separately_scored'].get('fin')), pct(rec['separately_scored'].get('quarter'))])
            if not variant:
                cost_rows.append([split, label, run_id, f"{b['tool_calls_per_seg']:.2f}",
                                  f"{b['prompt_tokens_per_seg']:,.0f}", f"{b['completion_tokens_per_seg']:,.0f}",
                                  f"{rec['thought_tokens']:,}", f"{b['latency_s_per_seg']:.1f}",
                                  f"{rec['wall_h']:.2f}", f"{rec['tool_gpu_h']:.2f}", f"{rec['api_usd']:.2f}"])
        data['splits'][split] = {'n_segments': len(segs), 'n_calls': len({g['call'] for g in segs}),
                                 'queue_hours': QUEUE_HOURS[split], 'systems': out}
        write_table(f'main_{split}', ['Exp.', 'System', 'run_id', 'Core entity acc % [95% CI]', 'Correct',
                                      'WER % [95% CI]', 'Entity WER %', 'Fixed / broken', 'Segments better / worse',
                                      'Harmful edit rate %', 'Entity break rate %'], rows)
    write_table('entity_types', ['Split', 'System'] + [f'{t} %' for t in types] + ['Financial terms %', 'Quarters %'],
                type_rows)
    write_table('behaviour_cost', ['Split', 'System', 'run_id', 'Tool calls / seg', 'Prompt tokens / seg',
                                   'Completion tokens / seg', 'Thought tokens', 'Latency / seg (s)', 'Wall time (h)',
                                   'Tool-server GPU (h)', 'API $'], cost_rows, notes=(
        'Tool calls, tokens and latency are per segment; prompt tokens add up every LLM call of the segment.',
        'Tool-server GPU counts the GPU time of the agent\'s own computed tool calls (Whisper, OWSM verify, the '
        'embedder); the harness\'s CTC-check verify calls and vLLM\'s time are not in it.',
        'The runs of a split ran 3 at a time on one L40S (g6e.2xlarge, $2.24/h), so wall times overlap: the GPU time of '
        'the queues was 2.95 h (Eval-10, 9 runs) and 2.50 h (Test-B, 4 runs).',
        'API $ is Gemini (gemini-3.8-flash at $0.75 / $3.75 per 1M input / output tokens; thoughts billed as output).'))
    (ROOT / 'results' / 'tables' / 'figures_data.json').write_text(json.dumps(data, indent=1) + '\n', encoding='utf-8')
    for split, d in data['splits'].items():
        print(split, [(r['key'], round(100 * r['acc'], 2)) for r in d['systems']])
    return 0


if __name__ == '__main__':
    sys.exit(main())
