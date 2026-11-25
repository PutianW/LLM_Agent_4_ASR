# B1-F on Test-B

| Field | Value |
|---|---|
| Step | `20261125-0734_B_b1f-testb` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 07:34 UTC |
| Code | `792fda5` |
| Runs | `20261125-0639_b1f_testB_b1f` (code `87e9daa`) |

## What was done

E1 baseline B1-F on Test-B (stretch goal, approved): the B1 prompt sent to gemini-3.8-flash, thinking budget 0, JSON
edits; no audio, no tools, no checks (configs/b1f.yaml).

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-testB) after the FROZEN check:
scripts/tmux_run.sh 20261125-0639_b1f_testB_b1f /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1f --split testB --config configs/b1f.yaml
```

## Results

testB, 4,417 segments, 5,457 core entities; run `20261125-0639_b1f_testB_b1f` ([code] 87e9daa). B0 on the same split: 64.87%, WER 8.85%.

- core entity accuracy **84.63%** (4,618 / 5,457; B0 3,540); by type: PERSON 79.42% (1316/1657), ORG 85.95% (2135/2484), GPE 93.74% (704/751), LOC 92.45% (245/265), PRODUCT 72.67% (218/300)
- cased, raw entity accuracy 74.14%; separately scored terms: fin 97.42% (189/194), quarter 100.00% (41/41)
- WER 7.96% (B0 8.85%); entity WER 13.54% (B0 31.41%)
- harm: entities fixed / broken 1100 / 22; segments better / worse 1290 / 112; harmful edit rate 8.0%; share of segments made worse 2.5%
- behaviour: 1,632 segments edited, 2,214 edits, 0.00 tool calls, 2,614 prompt and 78 completion tokens and 5.6 s per segment

Eval-10 for comparison: 87.32%, WER 8.36%, 51 of 1,849 segments worse. Gemini spend: this run $11.00; total so far
$21.96 (README budget $20-50; the user's stop line $40). The run's [code] is freeze-v1 plus step folders and analysis/
only.

## Cost

Wall time 51.8 min; API cost $11.00; 0 retried service calls; 281,085 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0639_b1f_testB_b1f__run.log` | `exp/20261125-0639_b1f_testB_b1f/run.log` | 5 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
