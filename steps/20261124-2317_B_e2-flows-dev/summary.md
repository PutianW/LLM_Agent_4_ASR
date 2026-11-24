# E2 on dev: fixed pipeline (a) against ReAct (b); tau tuned

| Field | Value |
|---|---|
| Step | `20261124-2317_B_e2-flows-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 23:17 UTC |
| Code | `5ef6428` |
| Runs | `20261124-2236_agent_dev_agent_fixed` (code `dfe3e90`) |

## What was done

Ran E2 (a), the fixed pipeline of README's E2 (agent/flow_fixed.py, configs/agent_fixed.yaml), on dev and compared it
with E2 (b), the ReAct agent v1 (step agent-v1-dev). For the 3 lowest-confidence spans of h0, (a) runs lookup_terms,
search_docs with the span's text and listen_span with the top 5 lookup entries as hints, and listen_full once per
segment; then Qwen makes one decision over all the results (structured output), and the harness checks every proposed
edit. Then tau was tuned for the harness over the logged edits of v1, (a) and E3 kb (eval/rescore.py, evidence rule
rechecked with the current code, no new runs): -15, written into the agent configs (commit 5ef6428).

## How to reproduce

```bash
scripts/tmux_run.sh 20261124-2236_agent_dev_agent_fixed /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_fixed.yaml
/opt/p10/venvs/llm/bin/python -I eval/rescore.py exp/20261124-2236_agent_dev_agent_fixed --sweep-tau -25 -5 2.5 --recheck-evidence
/opt/p10/venvs/llm/bin/python -I eval/rescore.py exp/20261124-2236_agent_dev_agent_fixed --tau -15 --no-evidence-rule
```

## Results

Dev, 704 segments, 1,011 core entities (B0: 69.44%, WER 7.87%):

| Flow | run_id | tau | Core entity acc | Fixed / broken | WER | Segments better / worse |
|---|---|---|---|---|---|---|
| (a) fixed pipeline, as run | `20261124-2236_agent_dev_agent_fixed` | -10 | 74.78% | 58 / 4 | 7.56% | 142 / 64 |
| (a) fixed pipeline, evidence rechecked | same | -15 | **75.77%** | 69 / 5 | 7.65% | 149 / 99 |
| (a) with the CTC check only (README's reading of (a)) | same | -15 | 76.16% | 74 / 6 | 7.70% | 147 / 111 |
| (b) ReAct, agent v1, evidence rechecked | `20261124-2236_agent_dev_agent_v1` | -15 | 71.81% | 28 / 4 | 7.79% | 81 / 59 |

On dev the fixed pipeline beats ReAct by about 4 points of entity accuracy (40 entities): Qwen2.5-7B does better when
the tools are run for it than when it chooses them (v1 rarely listens: listen_full 5 times in 704 segments, against
once per segment in (a)). tau sweep (entity accuracy): (a) 75.47-75.77% for tau -25 to -12.5 (peak at -17.5 and -15),
(b) 71.81% for -27.5 to -15, E3 kb 71.91-72.01% for -25 to -12.5; -15 is the most conservative value where all three
are at or next to their peak. Behaviour of (a): 4,160 tool calls (5.9 per segment), 1.7k prompt and 146
completion tokens and 51 s per segment (its Whisper calls are serialized on the GPU).

## Cost

Wall time 37.8 min (shared with the v1 and E3 runs); tool-server GPU time about 33 min (Whisper); no API cost.

## Problems and fixes

No failure (0 retries). (a) and (b) ran on dfe3e90, before the last review fixes (harness 9142aec, verify's case
variants 97c5e41); their evidence results above are rechecked with the current rule, their deltas are the runs' own.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124-2236_agent_dev_agent_fixed__run.log` | `exp/20261124-2236_agent_dev_agent_fixed/run.log` | 2 KB | - |
| `logs/20261124_B_tuning.log` | `exp/worklogs/20261124_B_tuning.log` | 7 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

README defines the default agent as the ReAct flow (it is also E3's "both" and E4's budget 8); the fixed pipeline is
better on dev. Keeping the plan or making (a) the default is the user's decision. Both run on Eval-10 after the freeze.
