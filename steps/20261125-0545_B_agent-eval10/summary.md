# Default agent (ReAct v3, full harness) on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0545_B_agent-eval10` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 05:45 UTC |
| Code | `0ac909d` |
| Runs | `20261125-0341_agent_eval10_agent_v3` (code `f985873`) |

## What was done

The default agent on Eval-10 (configs/agent_v3.yaml): ReAct over vLLM with Qwen2.5-7B-Instruct, prompt v3 (spans as
first and last word), the five core tools (listen_full, listen_span, verify, lookup_terms, search_docs), the full
harness (output contract, evidence rule, CTC check at tau -15) and a budget of 8 tool calls. This one run is E1's
agent, E2 (b), E3's "both" and E4's budget 8; E4's variants without the evidence rule and without the CTC check are
rebuilt from its logged per-edit checks (analysis/eval_table.py), with no runs of their own.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0341_agent_eval10_agent_v3 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split eval10 --config configs/agent_v3.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0341_agent_eval10_agent_v3` ([code] f985873). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **71.20%** (1,674 / 2,351; B0 1,575); by type: PERSON 62.50% (370/592), ORG 68.77% (841/1223), GPE 92.92% (302/325), LOC 88.35% (91/103), PRODUCT 64.81% (70/108)
- cased, raw entity accuracy 61.42%; separately scored terms: fin 93.55% (58/62), quarter 91.67% (11/12)
- WER 9.27% (B0 9.40%); entity WER 25.64% (B0 29.35%)
- harm: entities fixed / broken 124 / 25; segments better / worse 371 / 283; harmful edit rate 43.3%; share of segments made worse 15.3%
- behaviour: 901 segments edited, 1,113 edits, 4.32 tool calls, 13,844 prompt and 530 completion tokens and 63.4 s per segment

E4's variants from this run's logged per-edit checks (analysis/eval_table.py; tau -15):

| System | run_id | Core entity acc | Fixed / broken | WER | Entity WER | Segments better / worse | Harmful edit rate | Entity break rate | Tool calls / seg | Latency / seg | API $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full harness (the run's own) | `20261125-0341_agent_eval10_agent_v3` | 71.20% (1,674) | 124 / 25 | 9.27% | 25.64% | 371 / 283 | 43.27% | 1.59% | 4.32 | 63.4 s | 0.00 |
| without the evidence rule | `20261125-0341_agent_eval10_agent_v3` (noev) | 71.50% (1,681) | 145 / 39 | 9.46% | 25.34% | 380 / 416 | 52.26% | 2.48% | 4.32 | 63.4 s | 0.00 |
| without the CTC check | `20261125-0341_agent_eval10_agent_v3` (noctc) | 71.16% (1,673) | 131 / 33 | 9.60% | 25.74% | 361 / 434 | 54.59% | 2.10% | 4.32 | 63.4 s | 0.00 |
| without both checks | `20261125-0341_agent_eval10_agent_v3` (none) | 70.27% (1,652) | 163 / 86 | 10.69% | 26.80% | 354 / 725 | 67.19% | 5.46% | 4.32 | 63.4 s | 0.00 |

Dev for comparison: 73.19%, WER 7.79%, 100 of 704 segments worse.

## Cost

Wall time 123.0 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0341_agent_eval10_agent_v3__run.log` | `exp/20261125-0341_agent_eval10_agent_v3/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
