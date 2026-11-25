# B1-F on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0401_B_b1f-eval10` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 04:01 UTC |
| Code | `e05f568` |
| Runs | `20261125-0342_b1f_eval10_b1f` (code `f985873`) |

## What was done

E1 baseline B1-F on Eval-10 (configs/b1f.yaml): the B1 prompt (h0 with confidence marks at theta 0.5, the 5-best differences and the call's word list) sent to gemini-3.8-flash, thinking budget 0 (tuned on dev), JSON edits; no audio, no tools, no evidence rule, no CTC check. The only Gemini model used, as README says.

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0342_b1f_eval10_b1f /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1f --split eval10 --config configs/b1f.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0342_b1f_eval10_b1f` ([code] f985873). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **87.32%** (2,053 / 2,351; B0 1,575); by type: PERSON 81.25% (481/592), ORG 87.24% (1067/1223), GPE 96.31% (313/325), LOC 93.20% (96/103), PRODUCT 88.89% (96/108)
- cased, raw entity accuracy 77.03%; separately scored terms: fin 96.77% (60/62), quarter 91.67% (11/12)
- WER 8.36% (B0 9.40%); entity WER 11.28% (B0 29.35%)
- harm: entities fixed / broken 489 / 11; segments better / worse 630 / 51; harmful edit rate 7.5%; share of segments made worse 2.8%
- behaviour: 765 segments edited, 1,052 edits, 0.00 tool calls, 2,504 prompt and 85 completion tokens and 4.8 s per segment

Dev for comparison: 89.12%, WER 7.00%, 13 of 704 segments worse. Gemini spend: this run $4.47 (estimate $4.2); total so far $10.95 (README budget $20-50).

## Cost

Wall time 18.6 min; API cost $4.47; 1 retried service calls; 109,213 thought tokens.

## Problems and fixes

One HTTP 503 from Gemini was retried as an outage and succeeded; no record was lost.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0342_b1f_eval10_b1f__run.log` | `exp/20261125-0342_b1f_eval10_b1f/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
