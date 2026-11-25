# Default agent (ReAct v3, full harness) on Test-B

| Field | Value |
|---|---|
| Step | `20261125-0907_B_agent-testb` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 09:07 UTC |
| Code | `d32d053` |
| Runs | `20261125-0638_agent_testB_agent_v3` (code `87e9daa`) |

## What was done

E1's agent on Test-B (stretch goal, approved): the default agent (configs/agent_v3.yaml; ReAct over vLLM with
Qwen2.5-7B-Instruct, prompt v3, the five core tools, the full harness with the CTC check at tau -15, budget 8), run once
on the 29 Test-B calls after Eval-10 had run without a crash.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-testB) after the FROZEN check:
scripts/tmux_run.sh 20261125-0638_agent_testB_agent_v3 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split testB --config configs/agent_v3.yaml
```

## Results

testB, 4,417 segments, 5,457 core entities; run `20261125-0638_agent_testB_agent_v3` ([code] 87e9daa). B0 on the same split: 64.87%, WER 8.85%.

- core entity accuracy **68.19%** (3,721 / 5,457; B0 3,540); by type: PERSON 60.05% (995/1657), ORG 65.86% (1636/2484), GPE 89.21% (670/751), LOC 89.81% (238/265), PRODUCT 60.67% (182/300)
- cased, raw entity accuracy 58.73%; separately scored terms: fin 89.69% (174/194), quarter 100.00% (41/41)
- WER 8.82% (B0 8.85%); entity WER 28.28% (B0 31.41%)
- harm: entities fixed / broken 240 / 59; segments better / worse 731 / 691; harmful edit rate 48.6%; share of segments made worse 15.6%
- behaviour: 2,010 segments edited, 2,472 edits, 4.33 tool calls, 13,875 prompt and 518 completion tokens and 32.3 s per segment

Eval-10 for comparison: 71.20%, WER 9.27%, 283 of 1,849 segments worse. The run's [code] is freeze-v1 plus step folders
and analysis/ only.

## Cost

Wall time 148.7 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0638_agent_testB_agent_v3__run.log` | `exp/20261125-0638_agent_testB_agent_v3/run.log` | 5 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
