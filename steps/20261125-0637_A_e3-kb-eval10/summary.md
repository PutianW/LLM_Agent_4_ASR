# E3 knowledge tools only on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0637_A_e3-kb-eval10` |
| Track | A |
| Status | done |
| Saved | 2026-11-25 06:37 UTC |
| Code | `f464f80-dirty` |
| Runs | `20261125-0545_agent_eval10_agent_e3_kb` (code `0ac909d`) |

## What was done

E3 on Eval-10 (configs/agent_e3_kb.yaml): the default agent (ReAct, prompt v3, the full harness with the CTC check through the tool server, budget 8) with the knowledge tools only (lookup_terms, search_docs). E3's "both" is the default agent's run.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0545_agent_eval10_agent_e3_kb /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split eval10 --config configs/agent_e3_kb.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0545_agent_eval10_agent_e3_kb` ([code] 0ac909d). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **71.59%** (1,683 / 2,351; B0 1,575); by type: PERSON 65.20% (386/592), ORG 68.52% (838/1223), GPE 91.69% (298/325), LOC 86.41% (89/103), PRODUCT 66.67% (72/108)
- cased, raw entity accuracy 61.76%; separately scored terms: fin 93.55% (58/62), quarter 91.67% (11/12)
- WER 9.41% (B0 9.40%); entity WER 25.51% (B0 29.35%)
- harm: entities fixed / broken 123 / 15; segments better / worse 269 / 283; harmful edit rate 51.3%; share of segments made worse 15.3%
- behaviour: 755 segments edited, 918 edits, 3.85 tool calls, 9,192 prompt and 446 completion tokens and 26.9 s per segment

Dev for comparison: 74.28%. The run's [code] is freeze-v1 plus step folders and analysis/ only.

## Cost

Wall time 51.9 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0545_agent_eval10_agent_e3_kb__run.log` | `exp/20261125-0545_agent_eval10_agent_e3_kb/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
