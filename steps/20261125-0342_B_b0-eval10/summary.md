# B0 on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0342_B_b0-eval10` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 03:42 UTC |
| Code | `aa3f3de` |
| Runs | `20261125-0340_b0_eval10_b0` (code `f985873`) |

## What was done

E1's first test run after the freeze: B0, the OWSM-CTC v4 1B greedy output (h0 of cache/frontend/eval10.jsonl, decoded by the frozen front end), scored on Eval-10. Every other Eval-10 system is compared with it.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0340_b0_eval10_b0 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b0 --split eval10 --config configs/b0.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0340_b0_eval10_b0` ([code] f985873). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **66.99%** (1,575 / 2,351; B0 1,575); by type: PERSON 60.14% (356/592), ORG 62.96% (770/1223), GPE 91.08% (296/325), LOC 87.38% (90/103), PRODUCT 58.33% (63/108)
- cased, raw entity accuracy 57.85%; separately scored terms: fin 93.55% (58/62), quarter 91.67% (11/12)
- WER 9.40% (B0 9.40%); entity WER 29.35% (B0 29.35%)
- harm: entities fixed / broken 0 / 0; segments better / worse 0 / 0; harmful edit rate -; share of segments made worse 0.0%
- behaviour: 0 segments edited, 0 edits, 0.00 tool calls, 0 prompt and 0 completion tokens and 0.0 s per segment

Dev for comparison: 69.44%, WER 7.87%.

## Cost

Wall time 0.1 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0340_b0_eval10_b0__run.log` | `exp/20261125-0340_b0_eval10_b0/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
