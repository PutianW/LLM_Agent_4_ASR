# E3 no tools on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0558_A_e3-none-eval10` |
| Track | A |
| Status | done |
| Saved | 2026-11-25 05:58 UTC |
| Code | `de508ed` |
| Runs | `20261125-0546_agent_eval10_agent_e3_none` (code `de508ed`) |

## What was done

E3 on Eval-10 (configs/agent_e3_none.yaml): the default agent (ReAct, prompt v3, the full harness with the CTC check through the tool server, budget 8) with no tools (the agent prompt and the full harness, zero tools). E3's "both" is the default agent's run.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0546_agent_eval10_agent_e3_none /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split eval10 --config configs/agent_e3_none.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0546_agent_eval10_agent_e3_none` ([code] de508ed). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **65.76%** (1,546 / 2,351; B0 1,575); by type: PERSON 57.26% (339/592), ORG 62.39% (763/1223), GPE 89.85% (292/325), LOC 87.38% (90/103), PRODUCT 57.41% (62/108)
- cased, raw entity accuracy 56.83%; separately scored terms: fin 93.55% (58/62), quarter 91.67% (11/12)
- WER 9.62% (B0 9.40%); entity WER 30.25% (B0 29.35%)
- harm: entities fixed / broken 50 / 79; segments better / worse 265 / 423; harmful edit rate 61.5%; share of segments made worse 22.9%
- behaviour: 1,020 segments edited, 1,390 edits, 0.00 tool calls, 760 prompt and 60 completion tokens and 5.6 s per segment

Dev for comparison: 67.95%, 146 of 704 segments worse. The run's [code] is freeze-v1 plus step folders and analysis/ only.

## Cost

Wall time 11.1 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0546_agent_eval10_agent_e3_none__run.log` | `exp/20261125-0546_agent_eval10_agent_e3_none/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
