"""Score an agent run under another harness setting, from its logged edits (README, Experiments: E4's variants without
the evidence rule or without the CTC check need no runs of their own; tau is tuned the same way on dev).

Every agent record lists every edit the agent proposed with its evidence-rule result and its CTC delta (CLAUDE.md, Run
outputs), so the final hypothesis under any (evidence_rule, ctc_check, tau) can be rebuilt by applying the proposed
edits that the setting keeps to h0.

Usage (dev only before the freeze; scripts/run.py's rule applies: never score eval10 or testB before freeze-v1):
  python -I eval/rescore.py exp/<run_id> [--tau T] [--no-evidence-rule] [--no-ctc-check]
                           (tau defaults to the run's own, from results/<run_id>/config.yaml)
  python -I eval/rescore.py exp/<run_id> --sweep-tau -30 5 1      # a table of tau values
  ... --recheck-evidence   recompute each edit's evidence-rule result with the current agent/harness.py, from the run's
                           own logged tool results and the front-end record (runs made before a harness fix become
                           comparable with later ones; verify's delta is the run's own)
Prints scores only (no text).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.harness import check_evidence, evidence_sources  # noqa: E402
from agent.schema import apply  # noqa: E402
from eval import metrics as M  # noqa: E402
from scripts.runlib import ROOT, TEST_SPLITS, manifest, read_jsonl  # noqa: E402


def recheck(outputs, fe):
    """The outputs with each proposed edit's evidence_ok recomputed by the current harness."""
    out = []
    for o in outputs:
        rec = fe[o['utt_id']]
        srcs = evidence_sources(rec, o.get('tool_calls') or [])
        props = [{**p, 'evidence_ok': check_evidence(rec['words'], p, srcs)[0]} for p in o.get('proposed', [])]
        out.append({**o, 'proposed': props})
    return out


def rebuilt(outputs, evidence_rule=True, ctc_check=True, tau=0.0):
    out = []
    for o in outputs:
        words = o['h0'].split()
        keep = [p for p in o.get('proposed', [])
                if (p.get('evidence_ok') or not evidence_rule)
                and ((p.get('delta') is not None and p['delta'] >= tau) or not ctc_check)]
        edits = [{k: p[k] for k in ('w_start', 'w_end', 'replacement')} for p in keep]
        out.append({**o, 'hyp': ' '.join(apply(words, edits)), 'edits': edits, 'abstain': not edits})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('run_dir')
    ap.add_argument('--tau', type=float, default=None, help="default: the run's tau (results/<run_id>/config.yaml)")
    ap.add_argument('--no-evidence-rule', action='store_true')
    ap.add_argument('--no-ctc-check', action='store_true')
    ap.add_argument('--sweep-tau', nargs=3, type=float, metavar=('LO', 'HI', 'STEP'))
    ap.add_argument('--recheck-evidence', action='store_true')
    args = ap.parse_args()
    run_dir = Path(args.run_dir)
    split = run_dir.name.split('_')[2]
    frozen = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '-q', '--verify', 'refs/tags/freeze-v1'],
                            capture_output=True).returncode == 0
    if split in TEST_SPLITS and not frozen:
        print(f'{split} is a test split and freeze-v1 does not exist: no scores before the freeze', file=sys.stderr)
        return 2
    if args.tau is None and not args.sweep_tau:
        cfg_path = ROOT / 'results' / run_dir.name / 'config.yaml'
        if not cfg_path.exists():
            print(f'no {cfg_path.relative_to(ROOT)}: pass --tau', file=sys.stderr)
            return 2
        import yaml
        args.tau = float(yaml.safe_load(cfg_path.read_text())['config']['tau'])
    outputs = read_jsonl(run_dir / 'outputs.jsonl')
    if args.recheck_evidence:
        fe = {r['utt_id']: r for r in read_jsonl(ROOT / 'cache' / 'frontend' / f'{split}.jsonl')}
        outputs = recheck(outputs, fe)
    segs = [g for g in manifest(split) if g['utt_id'] in {o['utt_id'] for o in outputs}]
    taus = [args.tau]
    if args.sweep_tau:
        lo, hi, step = args.sweep_tau
        taus = [round(lo + k * step, 4) for k in range(int(round((hi - lo) / step)) + 1)]
    print('| evidence rule | CTC check | tau | entity acc | fixed / broken | WER | segments better / worse | edited |')
    print('|---|---|---|---|---|---|---|---|')
    for tau in taus:
        outs = rebuilt(outputs, not args.no_evidence_rule, not args.no_ctc_check, tau)
        s = M.score_run(segs, outs)
        e, h = s['entity_acc'], s['harm']
        print(f"| {'on' if not args.no_evidence_rule else 'off'} | {'on' if not args.no_ctc_check else 'off'} | {tau:g} | "
              f"{e['acc']:.4f} ({e['correct']}/{e['n']}) | {h['entities_fixed']} / {h['entities_broken']} | "
              f"{s['wer']['wer']:.4f} | {h['segments_better']} / {h['segments_worse']} | "
              f"{s['behaviour']['edited_segments']} |")
    return 0


if __name__ == '__main__':
    sys.exit(main())
