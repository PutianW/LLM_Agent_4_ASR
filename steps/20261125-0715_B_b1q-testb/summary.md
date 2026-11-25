# B1-Q on Test-B

| Field | Value |
|---|---|
| Step | `20261125-0715_B_b1q-testb` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 07:15 UTC |
| Code | `5ae3b53` |
| Runs | `20261125-0641_b1q_testB_b1q` (code `5ae3b53`) |

## What was done

E1 baseline B1-Q on Test-B (stretch goal, approved): Qwen2.5-7B-Instruct through vLLM with the B1 prompt (h0 with confidence marks at theta 0.5, the 5-best differences and the call's word list), JSON edits; no audio, no tools, no evidence rule, no CTC check (configs/b1q.yaml).

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-testB) after the FROZEN check:
scripts/tmux_run.sh 20261125-0641_b1q_testB_b1q /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1q --split testB --config configs/b1q.yaml
```

## Results

testB, 4,417 segments, 5,457 core entities; run `20261125-0641_b1q_testB_b1q` ([code] 5ae3b53). B0 on the same split: 64.87%, WER 8.85%.

- core entity accuracy **65.66%** (3,583 / 5,457; B0 3,540); by type: PERSON 57.27% (949/1657), ORG 63.12% (1568/2484), GPE 88.15% (662/751), LOC 88.68% (235/265), PRODUCT 56.33% (169/300)
- cased, raw entity accuracy 56.53%; separately scored terms: fin 86.08% (167/194), quarter 100.00% (41/41)
- WER 9.32% (B0 8.85%); entity WER 30.60% (B0 31.41%)
- harm: entities fixed / broken 243 / 200; segments better / worse 710 / 1326; harmful edit rate 65.1%; share of segments made worse 30.0%
- behaviour: 2,934 segments edited, 4,504 edits, 0.00 tool calls, 2,666 prompt and 68 completion tokens and 7.4 s per segment

Eval-10 for comparison: 68.23%, WER 9.75%, 551 of 1,849 segments worse. The run's [code] is freeze-v1 plus step folders and analysis/ only.

## Cost

Wall time 34.0 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0641_b1q_testB_b1q__run.log` | `exp/20261125-0641_b1q_testB_b1q/run.log` | 5 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
