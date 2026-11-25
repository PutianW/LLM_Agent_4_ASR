"""The results table of one split: every finished system, plus the variants that are scored from logged checks.

README, Experiments: E4's variants without the evidence rule or without the CTC check are rebuilt from the default
agent's logged per-edit checks (evidence_ok, delta), and E2 (a) is reported both as README defines it (CTC check only,
the run's own setting) and with the full harness of (b) (to compare the flows alone), both from the same run. Rebuilt
rows use the run's own tau and its logged checks (the frozen harness wrote them), and are scored with eval/metrics.py
like every run.

Usage:  python -I analysis/eval_table.py <split> <label>=<run_id>[:<variant>] ...
        variant: full (evidence rule and CTC check), noev (no evidence rule), noctc (no CTC check), none (neither);
        without a variant the run's own metrics.json is used.
Prints a Markdown table (scores only, no text). Test splits are refused before freeze-v1 exists.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval import metrics as M  # noqa: E402
from eval.rescore import rebuilt  # noqa: E402
from scripts.runlib import TEST_SPLITS, manifest, read_jsonl  # noqa: E402

VARIANTS = {'full': (True, True), 'noev': (False, True), 'noctc': (True, False), 'none': (False, False)}


def frozen():
    return subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '-q', '--verify', 'refs/tags/freeze-v1'],
                          capture_output=True).returncode == 0


def scores_of(split, run_id, variant):
    m = json.loads((ROOT / 'results' / run_id / 'metrics.json').read_text())
    if not variant:
        return m['scores'], m['counts']
    import yaml
    tau = float(yaml.safe_load((ROOT / 'results' / run_id / 'config.yaml').read_text())['config']['tau'])
    ev, ctc = VARIANTS[variant]
    outs = rebuilt(read_jsonl(ROOT / 'exp' / run_id / 'outputs.jsonl'), ev, ctc, tau)
    segs = [g for g in manifest(split) if g['utt_id'] in {o['utt_id'] for o in outs}]
    return M.score_run(segs, outs), m['counts']


def pct(x):
    return '-' if x is None else f'{x:.2%}'


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    split, rows = sys.argv[1], sys.argv[2:]
    if split in TEST_SPLITS and not frozen():
        print(f'{split} is a test split and freeze-v1 does not exist: no scores before the freeze', file=sys.stderr)
        return 2
    print('| System | run_id | Core entity acc | Fixed / broken | WER | Entity WER | Segments better / worse | '
          'Harmful edit rate | Entity break rate | Tool calls / seg | Latency / seg | API $ |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for row in rows:
        label, _, spec = row.partition('=')
        run_id, _, variant = spec.partition(':')
        s, c = scores_of(split, run_id, variant)
        e, h, b = s['entity_acc'], s['harm'], s['behaviour']
        tag = f' ({variant})' if variant else ''
        print(f"| {label} | `{run_id}`{tag} | {pct(e['acc'])} ({e['correct']:,}) | {h['entities_fixed']} / "
              f"{h['entities_broken']} | {pct(s['wer']['wer'])} | {pct(s['entity_wer']['wer'])} | "
              f"{h['segments_better']} / {h['segments_worse']} | {pct(h.get('harmful_edit_rate'))} | "
              f"{pct(h.get('entity_break_rate'))} | {b['tool_calls_per_seg']:.2f} | {b['latency_s_per_seg']:.1f} s | "
              f"{c.get('api_usd', 0):.2f} |")
    return 0


if __name__ == '__main__':
    sys.exit(main())
