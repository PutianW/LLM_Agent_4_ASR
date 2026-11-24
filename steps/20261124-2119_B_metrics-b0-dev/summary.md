# eval/metrics.py and B0 scores on dev

| Field | Value |
|---|---|
| Step | `20261124-2119_B_metrics-b0-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 21:19 UTC |
| Code | `538cd44` |
| Runs | `20261124-2117_b0_dev_b0` (code `47e9811`), `20261124-2103_b0_dev_b0` (code `ec83771`), `20261124-2105_b0_dev_b0` (code `0b08822`, `f8dfc81`) |

## What was done

Wrote `eval/metrics.py` (from `eval/edit_eval.py`'s alignment and McNemar) with 20 unit tests in
`eval/test_metrics.py`, and scored B0 (OWSM-CTC v4 greedy output) on dev through `scripts/run.py`, which writes
`results/<run_id>/config.yaml` and `metrics.json` and computes no scores on eval10/testB before the freeze. Scoring
follows README's Metrics: Whisper's EnglishTextNormalizer on both sides with entity spans mapped through it (the
reference is normalized piecewise at entity edges, with a whole-text fallback), strict exact match per reference
entity (every word matched, nothing inserted inside), corpus WER, entity WER, the separately scored terms, cased raw
entity accuracy, the harm numbers against h0, behaviour and cost, and per-call counts for the bootstrap. An
adversarial review workflow (spec, cross-implementation and span-mapping lenses, each finding re-checked) audited it.

## How to reproduce

```bash
/opt/p10/venvs/audio/bin/python -I eval/test_metrics.py
/opt/p10/venvs/audio/bin/python -I scripts/run.py --system b0 --split dev --config configs/b0.yaml --run-id 20261124-2117_b0_dev_b0
```

## Results

B0 on dev, `20261124-2117_b0_dev_b0` (704 segments, final manifests):

| Metric | B0 |
|---|---|
| Core entity accuracy | **68.84%** (696 / 1011) |
| PERSON / ORG / GPE / LOC / PRODUCT | 57.5% (315) / 70.7% (440) / 95.9% (121) / 90.3% (31) / 57.7% (104) |
| Separately scored: fin / quarter | 25/27 / 1/1 |
| Cased raw entity accuracy | 51.43% |
| WER | **7.84%** (2921 / 37241) |
| Entity WER | 27.24% (346 / 1270) |

Harm numbers are zero by construction for B0 (hyp = h0).

## Cost

Scoring 704 segments takes about 5 s on one CPU core; no GPU; no API cost.

## Problems and fixes

Scoring clean-ups found on dev and by the review, applied to references and hypotheses alike before Whisper's
normalizer (`metrics.clean`): HTML entities unescaped (OWSM writes "P&amp;L"); dotted letter abbreviations without
periods (references write "US", OWSM "U.S.", which the normalizer made "us" and "u s": GPE accuracy went from 61.7%
to 92.5% on dev with this alone); repeated periods and the ellipsis character as one period (OWSM writes a period at
the end of its window even after a sentence's own, which the normalizer left as a word). The cased raw view now reads
each reference word with its punctuation (a sentence-final "U.S." could never match before), and never-scored stop
entities no longer cut the reference. Earlier B0 dev runs scored before these fixes or on superseded manifests are
not reported (their results were moved to `exp/<run_id>/superseded_results/`).

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_B_metrics-b0-dev.log` | `exp/worklogs/20261124_B_metrics-b0-dev.log` | 223 B | - |
| `logs/20261124-2117_b0_dev_b0__run.log` | `exp/20261124-2117_b0_dev_b0/run.log` | 1 KB | - |
| `logs/20261124-2103_b0_dev_b0__run.log` | `exp/20261124-2103_b0_dev_b0/run.log` | 1 KB | - |
| `logs/20261124-2105_b0_dev_b0__run.log` | `exp/20261124-2105_b0_dev_b0/run.log` | 2 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The agent and B1 runs score through the same `scripts/run.py` path. Scores on eval10/testB stay off until the
freeze-v1 tag exists. analysis/stats.py (after the freeze) can bootstrap over `per_call` in metrics.json.
