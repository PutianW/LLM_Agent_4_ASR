"""One entry point for the systems (CLAUDE.md, Code to build).

Usage (long runs from a tmux window through scripts/tmux_run.sh):
  python -I scripts/run.py --system b0 --split dev --config configs/b0.yaml [--run-id ID] [--limit N] [--set KEY=VALUE]

Systems: b0 copies h0 from the front-end cache (cache/frontend/<split>.jsonl); agent runs the ReAct agent
(agent/react.py) over vLLM with the tool server (or fake tools, config `fake_tools: true`); b1q and b1f are the
LLM-only baselines (baselines/b1.py) with Qwen through vLLM and gemini-3.8-flash. Run agent, b1q and b1f from the llm
env (/opt/p10/venvs/llm), b0 from either. B1-F's records carry their API cost; the run's [metrics] line sums it.
Writes exp/<run_id>/outputs.jsonl, one record per segment in manifest order:
  utt_id, hyp (the final hypothesis), h0, edits ([{w_start, w_end, replacement}] over h0's words), abstain,
  proposed (every edit the system proposed, with its checks; agent only), tool_calls, tokens, latency_s
and, when the split may be scored, results/<run_id>/config.yaml and metrics.json (eval/metrics.py); a --limit test
run keeps its metrics.json in exp/<run_id>/ instead. Before the freeze
(no freeze-v1 tag), a run on eval10 or testB computes no scores: its [metrics] line holds counts, timings and cost only.
The runner is resumable: it skips utt_ids already in outputs.jsonl and flushes after every segment.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.runlib import (JsonlWriter, ROOT, SPLITS, TEST_SPLITS, done_ids, get_logger, git_describe,  # noqa: E402
                            load_config, make_run_id, manifest, read_jsonl, write_results)

SYSTEMS = ('b0', 'agent', 'b1q', 'b1f')


def frozen():
    out = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '-q', '--verify', 'refs/tags/freeze-v1'],
                         capture_output=True, text=True)
    return out.returncode == 0


def run_b0(seg, fe):
    return {'utt_id': seg['utt_id'], 'hyp': fe['h0'], 'h0': fe['h0'], 'edits': [], 'abstain': True, 'proposed': [],
            'tool_calls': [], 'tokens': {'prompt': 0, 'completion': 0}, 'latency_s': 0.0}


def run_parallel(system, todo, fe, cfg, writer, log, total, already):
    """Segments in parallel (CLAUDE.md: 16-32 concurrent requests to vLLM; fewer for the Gemini API), each written
    as soon as it is done. An outage stops the run: the unfinished segments are not written, so a resume redoes them.
    Returns the exit code."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from agent.tools import FakeTools, Outage, ToolClient
    services = []
    if system in ('agent', 'b1q'):
        from agent.react import LLM
        llm = LLM(cfg['llm']['url'], cfg['llm']['model'], log=log)
        services.append(('llm', llm))
    if system == 'agent':
        if cfg.get('flow', 'react') == 'fixed':  # E2 (a)
            from agent.flow_fixed import run_segment
        else:  # E2 (b), the default
            from agent.react import run_segment
        tools = FakeTools(fe, real_kb=cfg.get('real_kb', False)) if cfg.get('fake_tools') else ToolClient(log=log)
        services.append(('tools', tools))
        fn = lambda rec: run_segment(rec, llm, tools, cfg)  # noqa: E731
    elif system == 'b1q':
        from baselines.b1 import run_b1q
        fn = lambda rec: run_b1q(rec, llm, cfg)  # noqa: E731
    else:
        from baselines.b1 import Gemini, run_b1f
        gem = Gemini(cfg, log=log)
        services.append(('gemini', gem))
        fn = lambda rec: run_b1f(rec, gem, cfg)  # noqa: E731
    k = already
    ex = ThreadPoolExecutor(cfg.get('concurrency', 16))
    futs = [ex.submit(fn, fe[g['utt_id']]) for g in todo]
    code, failed = 0, False
    try:
        for f in as_completed(futs):
            writer.write(f.result())
            k += 1
            if k % 50 == 0:
                log.info('[progress] %d/%d', k, total)
    except Outage as e:
        log.error('[outage] %s; stopping without the unfinished segments (a resume redoes them)', e)
        code = 3
    except BaseException:  # a bug or Ctrl-C: stop sending the queued segments, then fail
        failed = True
        raise
    finally:
        stop = failed or code != 0
        ex.shutdown(wait=not stop, cancel_futures=stop)
    retries = {name: getattr(obj, 'retries', 0) for name, obj in services}
    log.info('[retries] %s', ' '.join(f'{name}={n}' for name, n in retries.items()))
    return code, sum(retries.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--system', required=True, choices=SYSTEMS)
    ap.add_argument('--split', required=True, choices=SPLITS)
    ap.add_argument('--config', required=True)
    ap.add_argument('--run-id')
    ap.add_argument('--limit', type=int, default=0, help='first N segments only (tests)')
    ap.add_argument('--set', action='append', default=[], metavar='KEY=VALUE',
                    help='override a config value (YAML; a dotted key reaches into a mapping), e.g. --set theta=0.3 or '
                         '--set gemini.thinking_budget=1024; tags the run_id')
    args = ap.parse_args()
    log = get_logger()
    cfg = load_config(args.config)
    import yaml
    tags = []
    for kv in args.set:  # KEY or a dotted path into a nested mapping (gemini.thinking_budget=1024)
        key, _, value = kv.partition('=')
        *parents, leaf = key.split('.')
        node = cfg
        for k in parents:
            node = node.get(k) if isinstance(node, dict) else None
        if not isinstance(node, dict) or leaf not in node:
            raise SystemExit(f'--set {key}: no such key in {args.config}')
        node[leaf] = yaml.safe_load(value)
        tags.append(f"{leaf.replace('_', '')}{value}")  # no '_' in a run_id's config part
    if args.limit:
        tags.append(f'lim{args.limit}')
    run_id = args.run_id or make_run_id(args.system, args.split, args.config, '-'.join(tags))
    run_dir = ROOT / 'exp' / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    code_at_start = git_describe()
    log.info('[code] %s', code_at_start)
    log.info('[run] %s system=%s split=%s config=%s limit=%s', run_id, args.system, args.split, args.config,
             args.limit or 'none')

    segs = manifest(args.split)
    if args.limit:
        segs = segs[:args.limit]
    fe_path = ROOT / cfg['frontend'].format(split=args.split)
    fe = {r['utt_id']: r for r in read_jsonl(fe_path)}
    missing = [g['utt_id'] for g in segs if g['utt_id'] not in fe]
    if missing:
        log.error('[stop] %d of %d segments are not in %s; decode the split first', len(missing), len(segs), fe_path)
        return 2
    stale = [g['utt_id'] for g in segs if (fe[g['utt_id']]['t0'], fe[g['utt_id']]['t1']) != (g['t0'], g['t1'])]
    if stale:
        log.error('[stop] %d segments of %s have other windows than the manifest; decode the split again',
                  len(stale), fe_path)
        return 2
    out_path = run_dir / 'outputs.jsonl'
    done = done_ids(out_path)
    todo = [g for g in segs if g['utt_id'] not in done]
    log.info('[resume] %d of %d segments already in %s; %d to run', len(segs) - len(todo), len(segs), out_path,
             len(todo))
    writer = JsonlWriter(out_path)
    t0 = time.time()
    retries = 0
    if args.system == 'b0':
        for k, g in enumerate(todo, 1):
            writer.write(run_b0(g, fe[g['utt_id']]))
            if (len(segs) - len(todo) + k) % 50 == 0:
                log.info('[progress] %d/%d', len(segs) - len(todo) + k, len(segs))
    else:
        code, retries = run_parallel(args.system, todo, fe, cfg, writer, log, len(segs), len(segs) - len(todo))
        if code:
            writer.close()
            return code
    writer.close()
    wall = time.time() - t0
    outputs = read_jsonl(out_path)
    counts = {'segments': len(segs), 'outputs': len(outputs), 'edited': sum(1 for o in outputs if o['edits']),
              'abstained': sum(1 for o in outputs if o['abstain']), 'tool_calls': sum(len(o['tool_calls']) for o in outputs),
              'prompt_tokens': sum(o['tokens']['prompt'] for o in outputs),
              'completion_tokens': sum(o['tokens']['completion'] for o in outputs),
              'thought_tokens': sum(o['tokens'].get('thoughts', 0) for o in outputs),
              'api_usd': round(sum(o.get('api_usd', 0.0) for o in outputs), 4),
              'latency_s_mean': round(sum(o['latency_s'] for o in outputs) / max(1, len(outputs)), 2),
              'retries': retries, 'wall_s': round(wall, 1)}  # retries and wall time of this invocation
    config = {'system': args.system, 'split': args.split, 'config_path': args.config, 'config': cfg, 'run_id': run_id,
              'code': code_at_start, 'frontend': str(fe_path.relative_to(ROOT))}
    may_score = args.split not in TEST_SPLITS or frozen()
    if not may_score:
        log.info('[metrics] split=%s %s', args.split, ' '.join(f'{k}={v}' for k, v in counts.items()))
        return 0
    try:
        from eval import metrics as M
    except ImportError:
        log.info('[metrics] split=%s %s (eval/metrics.py not written yet: no scores)', args.split,
                 ' '.join(f'{k}={v}' for k, v in counts.items()))
        return 0
    if args.limit:
        segs_by_id = {g['utt_id'] for g in segs}
        outputs = [o for o in outputs if o['utt_id'] in segs_by_id]
    scores = M.score_run(segs, outputs)
    summary = {'split': args.split, 'counts': counts, 'scores': scores}
    if args.limit:  # a test run: its numbers stay with the run, results/ holds full-split runs only
        (run_dir / 'metrics.json').write_text(json.dumps(summary, indent=2) + '\n')
    else:
        write_results(run_id, config, summary)
    log.info('[metrics] split=%s %s %s', args.split, ' '.join(f'{k}={v}' for k, v in counts.items()),
             M.headline(scores))
    return 0


if __name__ == '__main__':
    sys.exit(main())
