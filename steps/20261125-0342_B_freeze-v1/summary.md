# Pre-freeze review and fixes; freeze-v1; tool server on the frozen code; test decodes checked

| Field | Value |
|---|---|
| Step | `20261125-0342_B_freeze-v1` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 03:42 UTC |
| Code | `f985873` |
| Runs | none |

## What was done

The user chose to keep README's default agent (ReAct v3 with the full harness, configs/agent_v3.yaml) and to freeze.
Before tagging, a review workflow (wf_1ee23c26-201: three lenses on the diff since 9142aec, crash and hang risks,
silent corruption, test-set discipline; each finding re-checked by a refuting agent; 10 findings, 5 confirmed, all
minor) audited the code that would be frozen, and the confirmed ones were fixed in f985873 (no dev result changes:
none of the cases occurs on dev). scripts/test_queue.sh was run for real on dev with a throwaway copy of b0.yaml (never
committed). Then freeze-v1 was tagged at f985873 and pushed, the FROZEN check passed in this clone, the tool server was
restarted from it on the frozen code, and the Eval-10 and Test-B decodes were checked against the frozen front end.

## How to reproduce

```bash
/opt/p10/venvs/llm/bin/python -I agent/test_agent.py; /opt/p10/venvs/audio/bin/python -I eval/test_metrics.py
tmux new-window -d -t jobs -n queue-qtest2 "scripts/test_queue.sh dev 2 b0:qtest2_b0 2>&1 | tee -a exp/worklogs/20261125_B_queue-test2.log; exec bash"
git pull --rebase --autostash && git push origin main && git tag freeze-v1 && git push origin freeze-v1
p=(':(top)' ':(top,exclude)steps' ':(top,exclude)results' ':(top,exclude)analysis' ':(top,exclude)report' ':(top,exclude)README.md' ':(top,exclude)CLAUDE.md'); git pull --rebase --autostash && git fetch --tags && git diff --quiet freeze-v1 -- "${p[@]}" && test -z "$(git status --porcelain -- "${p[@]}")" && echo FROZEN
# tmux services:tool: Ctrl-C, then
/opt/p10/venvs/audio/bin/python -I asr/server.py 2>&1 | tee -a /opt/p10/exp/services/tool.log
git diff --stat 9bb81d5 freeze-v1 -- asr/ data_prep/ configs/    # eval10 decode 20261124-2124_frontend_eval10_owsm_ctc
git diff --stat e43c0b3 freeze-v1 -- asr/ data_prep/ configs/    # testB decode 20261124-2115_frontend_testB_owsm_ctc
```

## Results

No scores. Fixed before the tag (f985873):
- scripts/test_queue.sh: a short git or network failure during the FROZEN check (3 tries in about a minute) stopped
  the unattended queue, and the log did not say why. Now the network part (pull, fetch --tags) is retried with backoff
  for up to an hour with git's error in the log (tested with a simulated 100 s outage in a scratch repo: logged,
  retried, continued); the queue stops when the tree differs from freeze-v1 or has uncommitted changes, and says which.
  A job that cannot start stops the queue; a job whose tmux window is gone without an [exit] line frees its slot.
- agent/schema.py sentence_of (E4 without the contract) removed a leading "<digits>:" from every word, so a time such
  as 8:30 became a spurious edit; now only the numbered form loses its numbers.
- Span values written as strings or floats ("5", 5.0) skipped the +1 of the inclusive-to-exclusive conversion; they
  are now read as integers (schema.as_index), and anything else leaves the span out so the tool server reports it.
- eval/rescore.py scored at tau 0 unless told otherwise; it now takes the run's own tau from
  results/<run_id>/config.yaml (E2 (a)'s full-harness reading and E4's variants come from it).
Refuted or not defects (5): a mistyped config stops the queue late (by design), the v3 repair prompt still shows
[w_start, w_end) (not reproducible), the queue cannot see jobs of another queue, run.py takes no lock, and one
duplicate of the rescore finding.
Freeze: freeze-v1 = f985873, pushed; FROZEN printed in /home/putian/LLM_Agent_4_ASR; the tool server reports code
f985873. Test decodes: since their [code] commits (9bb81d5, e43c0b3; neither dirty), only asr/server.py and new agent and
B1 configs changed; none of the files the front end uses (asr/frontend.py, configs/owsm_ctc.yaml, data_prep/,
scripts/runlib.py) changed, and both manifests' SHA-256 match the decode (1,849 and 4,417 records): no new decode.

## Cost

Review workflow 30 min (13 agents, at most 15 dev requests to the services, no Gemini); fixes and tests 20 min;
freeze, restart and checks 2 min. No API cost.

## Problems and fixes

One queue test was started on a stale wait condition, so its throwaway config was removed before the queue read it
(the queue stopped with "no configs/qtest2_b0.yaml"); a clean-up command then got an empty path and was refused, so
nothing moved. The test was repeated with its own log (queue-test2) and passed.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125_B_prefreeze-fixes.log` | `exp/worklogs/20261125_B_prefreeze-fixes.log` | 225 B | - |
| `logs/20261125_B_queue-test.log` | `exp/worklogs/20261125_B_queue-test.log` | 656 B | - |
| `logs/20261125_B_queue-test2.log` | `exp/worklogs/20261125_B_queue-test2.log` | 425 B | - |
| `logs/20261125_B_freeze.log` | `exp/worklogs/20261125_B_freeze.log` | 1 KB | - |
| `logs/tool.log` | `/opt/p10/exp/services/tool.log` | 224 KB | cut from 49,071 lines (5.7 MB) to the first 200 and last 2,000 |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Eval-10's 9 configurations run through scripts/test_queue.sh (tmux jobs:queue-eval10, log
exp/worklogs/20261125_B_queue-eval10.log), at most 3 at a time; after it, Test-B for E1's 4 configurations if no
Eval-10 run crashed. Any change outside steps/, results/, analysis/, report/, README.md and CLAUDE.md now fails the
FROZEN check: ask the user first.
