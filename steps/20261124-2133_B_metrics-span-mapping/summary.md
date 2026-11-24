# Metrics: whole-text reference with region-widened entity spans

| Field | Value |
|---|---|
| Step | `20261124-2133_B_metrics-span-mapping` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 21:33 UTC |
| Code | `614e85c-dirty` |
| Runs | `20261124-2117_b0_dev_b0` (code `47e9811`, `06b5b01`, `614e85c`) |

## What was done

Settled the two metrics findings that the review confirmed still open at HEAD (eval/metrics.py is inside the
freeze check, so it had to be settled before freeze-v1). Whisper's normalizer works across words ("Acme's been" ->
"acme has been", "500. One" -> "501", and the "&" reading of commit 9bb81d5), so normalizing the reference in pieces at
entity edges could judge an entity on the wrong word or reject a verbatim hypothesis; on dev, a PRODUCT with nested ORG
entities around "&" ("X & Y") was scored wrong for any hypothesis with the spoken "and" (5 segments). Now the
whole-text normalization is always the reference, and each entity covers the region between the words around it that
align exactly to the piecewise normalization (the reviewer's region-widening mapping). In the cased raw view, tags are
no words again and a lone "&" reads "and". 25 unit tests, plus a dev-wide identity check: the reference scored as its
own hypothesis gives every entity right and no error in both views.

## How to reproduce

```bash
/opt/p10/venvs/audio/bin/python -I eval/test_metrics.py
# identity check (counts only): score data/earnings21/dev.jsonl's ref as hyp and h0 with eval.metrics.score_run
/opt/p10/venvs/audio/bin/python -I scripts/run.py --system b0 --split dev --config configs/b0.yaml --run-id 20261124-2117_b0_dev_b0   # re-scores
```

## Results

- Identity check on dev: 1,011 / 1,011 core entities in both views, 0 word errors, fin 27 / 27 (before: 1,006 core
  and 1,005 raw entities, 5 errors).
- B0 on dev, `20261124-2117_b0_dev_b0` re-scored (these replace the numbers of `metrics-review-fixes`): core entity accuracy
  **69.44%** (702 / 1011; PRODUCT 65/104 = 62.5%, was 60/104;
  the other types unchanged), WER **7.87%** (2936 / 37283), entity WER 26.98%, cased raw
  entity accuracy 51.53%. The reviewer's independent implementation predicted the same 702 / 1,011 and
  2,936 / 37,283.

## Cost

About 15 minutes; CPU only; no API cost.

## Problems and fixes

The first patch attempt failed on a garbled comment and changed nothing (the 21 old tests then passed on the old
code); re-applied against the real text. Known trade-off of the mapping: an entity whose words the normalizer merges
with a neighbour's ("Fortune 500. Two of them" -> "502") is judged together with that neighbour. Open, raw view only:
ConEC splits a few hyphenated compounds into two tokens ("non-" + "GAAP"), which a standard "non-GAAP" never matches.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_B_metrics-span-mapping.log` | `exp/worklogs/20261124_B_metrics-span-mapping.log` | 317 B | - |
| `logs/20261124-2117_b0_dev_b0__run.log` | `exp/20261124-2117_b0_dev_b0/run.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Keep the identity check green after any change to eval/metrics.py (it takes 5 s). The metrics are now what the
freeze should carry.
