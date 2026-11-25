# B1-Q on Eval-10

| Field | Value |
|---|---|
| Step | `20261125-0358_B_b1q-eval10` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 03:58 UTC |
| Code | `1b9fa51` |
| Runs | `20261125-0343_b1q_eval10_b1q` (code `462bd7e`) |

## What was done

E1 baseline B1-Q on Eval-10 (configs/b1q.yaml): Qwen2.5-7B-Instruct through vLLM gets, in one prompt, h0 with confidence marks (theta 0.5), the 5-best differences and the call's word list, and returns the JSON edits; no audio, no tools, no evidence rule, no CTC check. The run's [code] 462bd7e is freeze-v1 (f985873) plus step folders only (the FROZEN check passed before its start).

## How to reproduce

```bash
# started by scripts/test_queue.sh (tmux jobs:queue-eval10) after the FROZEN check:
scripts/tmux_run.sh 20261125-0343_b1q_eval10_b1q /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1q --split eval10 --config configs/b1q.yaml
```

## Results

eval10, 1,849 segments, 2,351 core entities; run `20261125-0343_b1q_eval10_b1q` ([code] 462bd7e). B0 on the same split: 66.99%, WER 9.40%.

- core entity accuracy **68.23%** (1,604 / 2,351; B0 1,575); by type: PERSON 59.63% (353/592), ORG 65.09% (796/1223), GPE 92.00% (299/325), LOC 87.38% (90/103), PRODUCT 61.11% (66/108)
- cased, raw entity accuracy 59.08%; separately scored terms: fin 93.55% (58/62), quarter 91.67% (11/12)
- WER 9.75% (B0 9.40%); entity WER 28.36% (B0 29.35%)
- harm: entities fixed / broken 107 / 78; segments better / worse 337 / 551; harmful edit rate 62.1%; share of segments made worse 29.8%
- behaviour: 1,260 segments edited, 1,917 edits, 0.00 tool calls, 2,550 prompt and 69 completion tokens and 7.1 s per segment

Dev for comparison: 70.72%, WER 8.37%, 213 of 704 segments worse. On Eval-10 too, B1-Q gains entities (+29 net: 107 fixed, 78 broken) but raises WER: it edits 1,260 of 1,849 segments and makes 551 worse.

## Cost

Wall time 13.8 min; API cost $0.00; 0 retried service calls; 0 thought tokens.

## Problems and fixes

None.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0343_b1q_eval10_b1q__run.log` | `exp/20261125-0343_b1q_eval10_b1q/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The other configurations of the queue.
