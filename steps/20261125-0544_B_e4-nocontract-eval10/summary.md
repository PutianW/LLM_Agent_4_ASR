# E4 without the output contract on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0544_B_e4-nocontract-eval10` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 05:44 UTC |
| Code | `79c592b` |
| Runs | `20261125-0401_agent_eval10_agent_e4_nocontract` (code `e05f568`) |

## What was done

E4 without the output contract on Eval-10 (configs/agent_e4_nocontract.yaml): the default agent (ReAct, prompt v3,
the five tools, budget 8), whose final answer is the corrected transcript as free text instead of JSON edits; it is
aligned to h0 like the n-best differences (agent/schema.edits_from_sentence), with no schema, no repair and no limit
on the number or length of edits. The evidence rule and the CTC check (tau -15) still act on every derived edit.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0401_agent_eval10_agent_e4_nocontract /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split eval10 --config configs/agent_e4_nocontract.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0401_agent_eval10_agent_e4_nocontract` ([code] e05f568). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **75.58%** (1,777 / 2,351; B0 1,575); by type: PERSON 66.55% (394/592), ORG 74.57% (912/1223), GPE 95.08% (309/325), LOC 92.23% (95/103), PRODUCT 62.04% (67/108)
- cased, raw entity accuracy 65.12%; separately scored terms: fin 96.77% (60/62), quarter 91.67% (11/12)
- WER 8.96% (B0 9.40%); entity WER 21.39% (B0 29.35%)
- harm: entities fixed / broken 252 / 50; segments better / worse 627 / 403; harmful edit rate 39.1%; share of segments made worse 21.8%
- behaviour: 1,299 segments edited, 2,782 edits, 4.31 tool calls, 13,370 prompt and 506 completion tokens and 52.8 s per segment

Dev for comparison: 77.74%, WER 7.45%, 163 of 704 segments worse. The default agent with the contract is still running; E4's comparison is in the Eval-10 table step. The run's [code] e05f568 is freeze-v1 plus step folders and analysis/ only.

## Cost

Wall time 102.3 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0401_agent_eval10_agent_e4_nocontract__run.log` | `exp/20261125-0401_agent_eval10_agent_e4_nocontract/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
