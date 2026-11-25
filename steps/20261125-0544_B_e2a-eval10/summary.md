# E2 (a) fixed pipeline on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0544_B_e2a-eval10` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 05:44 UTC |
| Code | `181dd44` |
| Runs | `20261125-0357_agent_eval10_agent_fixed` (code `1b9fa51`) |

## What was done

E2 (a) on Eval-10 (configs/agent_fixed.yaml): the fixed pipeline. For the 3 lowest-confidence spans of h0 it runs
lookup_terms, search_docs (span text) and listen_span (hints: top-5 lookups), runs listen_full once, then makes one LLM
decision (JSON edits); as README defines (a), the run keeps the edits that pass the CTC check only. The harness logs
both checks for every proposed edit, so the reading with the full harness of (b) (evidence rule and CTC check), which
compares the flows alone, is rebuilt from the same run (analysis/eval_table.py).

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0357_agent_eval10_agent_fixed /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split eval10 --config configs/agent_fixed.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0357_agent_eval10_agent_fixed` ([code] 1b9fa51). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **73.97%** (1,739 / 2,351; B0 1,575); by type: PERSON 65.20% (386/592), ORG 72.28% (884/1223), GPE 93.54% (304/325), LOC 88.35% (91/103), PRODUCT 68.52% (74/108)
- cased, raw entity accuracy 63.59%; separately scored terms: fin 95.16% (59/62), quarter 91.67% (11/12)
- WER 9.15% (B0 9.40%); entity WER 23.32% (B0 29.35%)
- harm: entities fixed / broken 195 / 31; segments better / worse 465 / 310; harmful edit rate 40.0%; share of segments made worse 16.8%
- behaviour: 1,064 segments edited, 1,494 edits, 5.57 tool calls, 1,411 prompt and 121 completion tokens and 54.8 s per segment

Both readings of E2 (a), from this one run (analysis/eval_table.py; tau -15):

| System | run_id | Core entity acc | Fixed / broken | WER | Entity WER | Segments better / worse | Harmful edit rate | Entity break rate | Tool calls / seg | Latency / seg | API $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E2 (a), CTC check only (README; the run's own) | `20261125-0357_agent_eval10_agent_fixed` | 73.97% (1,739) | 195 / 31 | 9.15% | 23.32% | 465 / 310 | 40.00% | 1.97% | 5.57 | 54.8 s | 0.00 |
| E2 (a), full harness (as (b)) | `20261125-0357_agent_eval10_agent_fixed` (full) | 73.71% (1,733) | 185 / 27 | 9.11% | 23.65% | 456 / 273 | 37.45% | 1.71% | 5.57 | 54.8 s | 0.00 |

The list above is the run's own reading (CTC check only). (b), the default agent, is still running; E2's comparison is in the Eval-10 table step. Dev for comparison: 75.96% (CTC only) and 75.67% (full harness). The run's [code] 1b9fa51 is freeze-v1 plus step folders and analysis/ only.

## Cost

Wall time 105.8 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0357_agent_eval10_agent_fixed__run.log` | `exp/20261125-0357_agent_eval10_agent_fixed/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
