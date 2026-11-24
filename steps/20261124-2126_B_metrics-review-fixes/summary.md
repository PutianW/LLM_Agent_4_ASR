# Metrics review fixes and B0 dev re-scored

| Field | Value |
|---|---|
| Step | `20261124-2126_B_metrics-review-fixes` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 21:26 UTC |
| Code | `06b5b01-dirty` |
| Runs | `20261124-2117_b0_dev_b0` (code `47e9811`, `06b5b01`) |

## What was done

Applied the confirmed findings of the adversarial metrics review (spec, cross-implementation and span-mapping
lenses; 8 findings, each re-checked by a refuting agent) to eval/metrics.py, with tests (21 now), and re-scored B0 on
dev from the same outputs. The clean-ups, the same for references and hypotheses: the ellipsis character counts as a
period; "&" between words is read "and" (the normalizer deletes "&" but keeps a spoken "and": "Johnson & Johnson"
could never match "Johnson and Johnson"); dotted abbreviations without a final period ("U.S", "U.S,") also lose their
periods; typographic apostrophes become ASCII. The cased raw view reads each reference word with its punctuation;
never-scored stop entities no longer cut the reference into pieces; when the piecewise reference differs from the
whole-text normalization, the spans are moved onto the whole text where they align.

## How to reproduce

```bash
/opt/p10/venvs/audio/bin/python -I eval/test_metrics.py
/opt/p10/venvs/audio/bin/python -I scripts/run.py --system b0 --split dev --config configs/b0.yaml --run-id 20261124-2117_b0_dev_b0   # re-scores, outputs unchanged
```

## Results

B0 on dev, `20261124-2117_b0_dev_b0` re-scored (these replace the numbers of the step `metrics-b0-dev`):

| Metric | before the fixes | now |
|---|---|---|
| Core entity accuracy | 68.84% (696 / 1,011) | **68.94%** (697 / 1011) |
| GPE | 95.9% | 96.7% (other types unchanged) |
| Cased raw entity accuracy | 51.43% | 51.53% |
| WER | 7.84% | **7.89%** (2941 / 37278) |
| Entity WER | 27.24% | 27.48% |

WER moves because "&" read as "and" adds words to both sides ("Q&A" is three words now).

## Cost

About 15 minutes; re-scoring takes 5 s of CPU; no GPU; no API cost.

## Problems and fixes

Open, minor: Whisper's number normalizer merges numbers across a sentence end ("Q4. One" -> "q 41", "2020. First" ->
"2021st"). Both sides get the same text, but the reference is normalized in pieces at entity edges, and the whole-text
fallback can then move a span onto the wrong word. Likely fix: normalize sentence by sentence (on both sides). Rare;
none was found among dev's entities.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_B_metrics-fixes.log` | `exp/worklogs/20261124_B_metrics-fixes.log` | 27 B | - |
| `logs/20261124-2117_b0_dev_b0__run.log` | `exp/20261124-2117_b0_dev_b0/run.log` | 2 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Fix the sentence-merging case above before the freeze (B track). Any later change to eval/metrics.py changes B0's
dev numbers too: re-score B0 with the same run_id (run.py resumes and rewrites results/<run_id>/metrics.json).
