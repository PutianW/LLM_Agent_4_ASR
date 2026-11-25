"""Significance of the differences between systems on one split (README, Metrics: "paired bootstrap over calls
(Earnings) ..., 10,000 resamples, plus exact McNemar on entities").

For each pair A -> B it reports B - A for core entity accuracy and for WER:
- a paired bootstrap over calls (10,000 resamples of the split's calls with replacement, seed 0): the 95% percentile
  interval of the difference and the share of resamples in which B is better than A;
- for entity accuracy, the exact McNemar test over the core entities (b = A right and B wrong, c = A wrong and B right;
  eval/edit_eval.mcnemar_exact).
Systems are given as label=run_id[:variant] as in analysis/eval_table.py (a variant is rebuilt from the run's logged
checks at its own tau); pairs as "A>B" over the labels.

Usage:  python -I analysis/stats.py <split> --system L=RUN[:variant] ... --pair A>B ... [--out PREFIX]
Prints a Markdown table (scores only, no text); with --out it also writes PREFIX.md and PREFIX.json (one object per pair,
for the report's tables). Test splits are refused before freeze-v1 exists.
"""
import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis.eval_table import VARIANTS, frozen  # noqa: E402
from eval import metrics as M  # noqa: E402
from eval.edit_eval import mcnemar_exact  # noqa: E402
from eval.rescore import rebuilt  # noqa: E402
from scripts.runlib import TEST_SPLITS, manifest, read_jsonl  # noqa: E402

B_RESAMPLES = 10000


def outputs_of(run_id, variant):
    outs = read_jsonl(ROOT / 'exp' / run_id / 'outputs.jsonl')
    if not variant:
        return outs
    import yaml
    tau = float(yaml.safe_load((ROOT / 'results' / run_id / 'config.yaml').read_text())['config']['tau'])
    ev, ctc = VARIANTS[variant]
    return rebuilt(outs, ev, ctc, tau)


def per_system(segs, outs):
    """(entity correctness in a fixed order, per call [correct, n entities, word errors, ref words])."""
    by_id = {o['utt_id']: o for o in outs}
    ents, calls = [], defaultdict(lambda: [0, 0, 0, 0])
    for g in segs:
        o = by_id[g['utt_id']]
        r = M.score_segment(g, o['hyp'], o['h0'])
        c = calls[g['call']]
        c[2] += r['err_hyp']
        c[3] += r['n_ref']
        for e in r['entities']:
            if e['group'] != 'core' or e['empty']:
                continue
            ents.append(bool(e['hyp'][0]))
            c[0] += int(e['hyp'][0])
            c[1] += 1
    return ents, dict(calls)


def bootstrap(ca, cb, num, den, better, seed=0):
    """95% interval of the pooled difference B - A over call resamples, and the share where B is better."""
    keys = sorted(ca)
    rng, K, ds = random.Random(seed), len(keys), []
    for _ in range(B_RESAMPLES):
        smp = [keys[rng.randrange(K)] for _ in range(K)]
        d = sum(cb[k][den] for k in smp)
        ds.append((sum(cb[k][num] for k in smp) - sum(ca[k][num] for k in smp)) / d if d else 0.0)
    ds.sort()
    return ds[int(.025 * B_RESAMPLES)], ds[int(.975 * B_RESAMPLES) - 1], sum(better(x) for x in ds) / B_RESAMPLES


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('split')
    ap.add_argument('--system', action='append', required=True)
    ap.add_argument('--pair', action='append', required=True)
    ap.add_argument('--out', help='also write PREFIX.md and PREFIX.json')
    args = ap.parse_args()
    if args.split in TEST_SPLITS and not frozen():
        print(f'{args.split} is a test split and freeze-v1 does not exist: no scores before the freeze', file=sys.stderr)
        return 2
    segs = manifest(args.split)
    systems = {}
    for spec in args.system:
        label, _, rv = spec.partition('=')
        run_id, _, variant = rv.partition(':')
        systems[label] = per_system(segs, outputs_of(run_id, variant))
    n_calls = len(next(iter(systems.values()))[1])
    lines = [f'{args.split}: {n_calls} calls; paired bootstrap over calls, {B_RESAMPLES:,} resamples (seed 0); '
             'exact McNemar over core entities. Differences are B - A, in points.', '',
             '| A -> B | Entity acc A / B | Δ entity acc [95% CI] | P(B better) | McNemar b / c, p | WER A / B | '
             'Δ WER [95% CI] | P(B lower WER) |',
             '|---|---|---|---|---|---|---|---|']
    print('\n'.join(lines))
    rows = []
    for pair in args.pair:
        a, _, b = pair.partition('>')
        (ea, ca), (eb, cb) = systems[a], systems[b]
        assert len(ea) == len(eb)
        acc_a, acc_b = sum(ea) / len(ea), sum(eb) / len(eb)
        lo, hi, p_acc = bootstrap(ca, cb, 0, 1, lambda x: x > 0)
        bb = sum(1 for x, y in zip(ea, eb) if x and not y)
        cc = sum(1 for x, y in zip(ea, eb) if y and not x)
        wa = sum(v[2] for v in ca.values()) / sum(v[3] for v in ca.values())
        wb = sum(v[2] for v in cb.values()) / sum(v[3] for v in cb.values())
        wlo, whi, p_wer = bootstrap(ca, cb, 2, 3, lambda x: x < 0)
        p_mc = mcnemar_exact(bb, cc)
        line = (f'| {a} -> {b} | {acc_a:.2%} / {acc_b:.2%} | {100 * (acc_b - acc_a):+.2f} [{100 * lo:+.2f}, '
                f'{100 * hi:+.2f}] | {p_acc:.3f} | {bb} / {cc}, {p_mc:.2g} | {wa:.2%} / {wb:.2%} | '
                f'{100 * (wb - wa):+.2f} [{100 * wlo:+.2f}, {100 * whi:+.2f}] | {p_wer:.3f} |')
        print(line)
        lines.append(line)
        rows.append({'a': a, 'b': b, 'n_entities': len(ea), 'n_calls': n_calls,
                     'acc_a': acc_a, 'acc_b': acc_b, 'd_acc': acc_b - acc_a, 'd_acc_ci': [lo, hi], 'p_b_better': p_acc,
                     'mcnemar_b': bb, 'mcnemar_c': cc, 'mcnemar_p': p_mc,
                     'wer_a': wa, 'wer_b': wb, 'd_wer': wb - wa, 'd_wer_ci': [wlo, whi], 'p_b_lower_wer': p_wer})
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out + '.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        meta = {'split': args.split, 'n_calls': n_calls, 'resamples': B_RESAMPLES, 'seed': 0,
                'systems': dict(s.partition('=')[::2] for s in args.system), 'pairs': rows}
        Path(args.out + '.json').write_text(json.dumps(meta, indent=1) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
