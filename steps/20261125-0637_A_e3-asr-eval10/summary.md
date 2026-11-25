# E3 ASR tools only on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0637_A_e3-asr-eval10` |
| Track | A |
| Status | done |
| Saved | 2026-11-25 06:37 UTC |
| Code | `f464f80` |
| Runs | `20261125-0543_agent_eval10_agent_e3_asr` (code `181dd44`) |

## What was done

E3 on Eval-10 (configs/agent_e3_asr.yaml): the default agent (ReAct, prompt v3, the full harness with the CTC check through the tool server, budget 8) with the ASR tools only (listen_full, listen_span, verify). E3's "both" is the default agent's run.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0543_agent_eval10_agent_e3_asr /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split eval10 --config configs/agent_e3_asr.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0543_agent_eval10_agent_e3_asr` ([code] 181dd44). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **70.06%** (1,647 / 2,351; B0 1,575); by type: PERSON 62.67% (371/592), ORG 67.21% (822/1223), GPE 91.69% (298/325), LOC 88.35% (91/103), PRODUCT 60.19% (65/108)
- cased, raw entity accuracy 60.95%; separately scored terms: fin 93.55% (58/62), quarter 91.67% (11/12)
- WER 9.29% (B0 9.40%); entity WER 26.73% (B0 29.35%)
- harm: entities fixed / broken 100 / 28; segments better / worse 287 / 212; harmful edit rate 42.5%; share of segments made worse 11.5%
- behaviour: 725 segments edited, 918 edits, 4.23 tool calls, 11,862 prompt and 427 completion tokens and 27.2 s per segment

Dev for comparison: 72.11%. The run's [code] is freeze-v1 plus step folders and analysis/ only.

## Cost

Wall time 52.7 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0543_agent_eval10_agent_e3_asr__run.log` | `exp/20261125-0543_agent_eval10_agent_e3_asr/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
