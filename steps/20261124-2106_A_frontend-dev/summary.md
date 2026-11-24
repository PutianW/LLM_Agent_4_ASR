# OWSM-CTC front end and the B0 runner on dev

| Field | Value |
|---|---|
| Step | `20261124-2106_A_frontend-dev` |
| Track | A |
| Status | done |
| Saved | 2026-11-24 21:06 UTC |
| Code | `4f7c930` |
| Runs | `20261124-2039_frontend_dev_owsm_ctc` (code `b11ba11`), `20261124-2057_frontend_dev_owsm_ctc` (code `7c57ac5`), `20261124-2101_frontend_dev_owsm_ctc` (code `c15987c`), `20261124-2041_b0_dev_b0` (code `b11ba11`) |

## What was done

Wrote `asr/frontend.py` and the resumable-runner helpers (`scripts/runlib.py`, `scripts/tmux_run.sh`), and
`scripts/run.py` with `--system b0`. Per segment, the front end zero-pads the audio to the model's 30 s window (espnet's
`best_path` does not pad a CTC-only model, and unpadded output was clearly worse), takes the greedy path as h0 (equal to
`Speech2Text.best_path` on the padded window on every test segment), aligns h0's tokens with torchaudio's CTC forced
alignment for word times and confidences (lowest token probability in the word), and keeps up to 5 distinct n-best
texts from a frame-synchronous CTC prefix beam search, rescored with their exact CTC log-likelihood. espnet's own
prefix search (`__call__`, beam 10) took 4-7 s per segment against about 0.03 s for this one. Tested on 5 dev
segments, then decoded dev for each manifest version (the boundary problems it showed are fixed in the manifests step).
The B0 runner copies h0 into `exp/<run_id>/outputs.jsonl` and refuses a front-end cache whose windows differ from the
manifest; the front end records the manifest's SHA-256 and refuses to append to a decode of another manifest.

## How to reproduce

```bash
# tests (5 dev segments), into exp/<run_id>/frontend.jsonl
/opt/p10/venvs/audio/bin/python -I asr/frontend.py --split dev --limit 5 --run-id <id>_frontend_dev_owsm_ctc-lim5 --out exp/<id>/frontend.jsonl
/opt/p10/venvs/audio/bin/python -I scripts/run.py --system b0 --split dev --config configs/b0.yaml --limit 5
# full dev decode (final manifests) -> cache/frontend/dev.jsonl
scripts/tmux_run.sh 20261124-2057_frontend_dev_owsm_ctc /opt/p10/venvs/audio/bin/python -I asr/frontend.py --split dev --config configs/owsm_ctc.yaml
```

## Results

Dev decode of the final manifests, `20261124-2057_frontend_dev_owsm_ctc`: 704 segments, 4.0 h of audio in 70.9 s
(RTF 0.0049, 0.10 s per segment, 0.02 GPU-hours), 35,644 h0 words, 3,520 n-best texts (5 per segment).
Boundary smoke test on dev (h0 against the reference after `eval/metrics.norm`, 704-709 segments):

| Manifests | first ref word deleted | last ref word deleted | extra word before | extra word after | WER |
|---|---|---|---|---|---|
| v1, estimated times (`20261124-2039_frontend_dev_owsm_ctc`, superseded) | 53 | 48 | 50 | 24 | 8.53% |
| v2 = final, aligned times (`20261124-2057_frontend_dev_owsm_ctc`) | 56 | 14 | 18 | 19 | 8.10% |
| v3, aligned times 0.15 s early (`20261124-2101_frontend_dev_owsm_ctc`, superseded) | 53 | 19 | 17 | 15 | 8.16% |

(8.10% here is before the scoring clean-ups of the metrics step; B0's official dev numbers are in that step.)
`20261124-2041_b0_dev_b0` ran B0 on the v1 decode without scores (eval/metrics.py did not exist yet).

## Cost

About 50 minutes of work; GPU: 3 dev decodes of about 71-79 s each plus tests, under 0.07 GPU-hours. No API cost.

## Problems and fixes

- Unpadded windows decode worse: every segment is zero-padded to 30 s, as the model card does.
- The model writes a period at the last frame of the padded window: word times come from a word's alphanumeric tokens
  and are clamped to the window (the text keeps the period).
- espnet's CTC prefix search is too slow for 7,000 segments: own frame-synchronous search over the same log-probs.
- The beam's scores are pruned lower bounds: the n-best is rescored with the exact CTC log-likelihood.
- The B0 runner's first full dev run (`20261124-2041_b0_dev_b0`) printed its log only to the terminal (tee was opened
  before the run folder existed); it was re-invoked with the same run_id, which resumed with nothing to do and wrote
  the log shown here.
- Superseded decodes are kept (not deleted) under `cache/frontend/superseded_manifest-v1/` and `-v3/`.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_A_frontend-dev.log` | `exp/worklogs/20261124_A_frontend-dev.log` | 2 KB | - |
| `logs/20261124-2039_frontend_dev_owsm_ctc__run.log` | `exp/20261124-2039_frontend_dev_owsm_ctc/run.log` | 1 KB | - |
| `logs/20261124-2057_frontend_dev_owsm_ctc__run.log` | `exp/20261124-2057_frontend_dev_owsm_ctc/run.log` | 1 KB | - |
| `logs/20261124-2101_frontend_dev_owsm_ctc__run.log` | `exp/20261124-2101_frontend_dev_owsm_ctc/run.log` | 1 KB | - |
| `logs/20261124-2041_b0_dev_b0__run.log` | `exp/20261124-2041_b0_dev_b0/run.log` | 477 B | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Front end on Eval-10 and Test-B with the final manifests (step `frontend-test`). For the tool server, `OwsmCtc` in
`asr/frontend.py` already has what verify and redecode_with_hints need: `log_probs(audio, text_prev)`, `ctc_logp`,
`align` and `text_to_ids`. Decodes of a split must be moved aside before a new manifest is decoded.
