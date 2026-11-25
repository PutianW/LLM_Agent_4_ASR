# B0 on Test-B

| Field | Value |
|---|---|
| Step | `20261125-0640_B_b0-testb` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 06:40 UTC |
| Code | `89d1dca` |
| Runs | `20261125-0637_b0_testB_b0` (code `87e9daa`) |

## What was done

E1 baseline B1-F on Eval-10 (configs/b1f.yaml): the B1 prompt (h0 with confidence marks at theta 0.5, the 5-best differences and the call's word list) sent to gemini-3.8-flash, thinking budget 0 (tuned on dev), JSON edits; no audio, no tools, no evidence rule, no CTC check. The only Gemini model used, as README says.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-testB) after the FROZEN check:
scripts/tmux_run.sh 20261125-0637_b0_testB_b0 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b0 --split testB --config configs/b0.yaml
```

## Results

testB, 4,417 segments, 5,457 core entities; run `20261125-0637_b0_testB_b0` ([code] 87e9daa). B0 on the same split: 64.87%, WER 8.85%.

- core entity accuracy **64.87%** (3,540 / 5,457; B0 3,540); by type: PERSON 56.73% (940/1657), ORG 61.55% (1529/2484), GPE 88.81% (667/751), LOC 89.81% (238/265), PRODUCT 55.33% (166/300)
- cased, raw entity accuracy 55.96%; separately scored terms: fin 86.60% (168/194), quarter 100.00% (41/41)
- WER 8.85% (B0 8.85%); entity WER 31.41% (B0 31.41%)
- harm: entities fixed / broken 0 / 0; segments better / worse 0 / 0; harmful edit rate -; share of segments made worse 0.0%
- behaviour: 0 segments edited, 0 edits, 0.00 tool calls, 0 prompt and 0 completion tokens and 0.0 s per segment

Dev for comparison: 74.28%. The run's [code] is freeze-v1 plus step folders and analysis/ only.

## Cost

Wall time 0.2 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0637_b0_testB_b0__run.log` | `exp/20261125-0637_b0_testB_b0/run.log` | 5 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
