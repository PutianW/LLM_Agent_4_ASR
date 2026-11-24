# Front-end decode of Eval-10 and Test-B (no scoring)

| Field | Value |
|---|---|
| Step | `20261124-2128_A_frontend-test` |
| Track | A |
| Status | done |
| Saved | 2026-11-24 21:28 UTC |
| Code | `37bff31` |
| Runs | `20261124-2041_frontend_eval10_owsm_ctc` (code `b11ba11`), `20261124-2041_frontend_testB_owsm_ctc` (code `b11ba11`), `20261124-2103_frontend_eval10_owsm_ctc` (code `09b0ecb`), `20261124-2103_frontend_testB_owsm_ctc` (code `09b0ecb`), `20261124-2117_frontend_eval10_owsm_ctc` (code `e43c0b3-dirty`), `20261124-2124_frontend_eval10_owsm_ctc` (code `9bb81d5`), `20261124-2115_frontend_testB_owsm_ctc` (code `e43c0b3`) |

## What was done

Ran the OWSM-CTC front end (asr/frontend.py, config configs/owsm_ctc.yaml) on Eval-10 and Test-B from tmux
windows: h0, n-best, word times and confidences into cache/frontend/{eval10,testB}.jsonl. Decoding only: no scores
were computed and no output was opened (the runs' [metrics] lines hold counts and timings only). The splits were
decoded three times because the manifests changed twice after dev checks and reviews (estimated times, then aligned
times, then one entity per span with clamped aligned times); each earlier decode was moved aside, not deleted, before
the next one.

## How to reproduce

```bash
scripts/tmux_run.sh 20261124-2124_frontend_eval10_owsm_ctc /opt/p10/venvs/audio/bin/python -I asr/frontend.py --split eval10 --config configs/owsm_ctc.yaml
scripts/tmux_run.sh 20261124-2115_frontend_testB_owsm_ctc /opt/p10/venvs/audio/bin/python -I asr/frontend.py --split testB --config configs/owsm_ctc.yaml
```

## Results

No scores (test splits, before the freeze). Final decodes, from the final manifests (code: see the Runs row):

| Split | run_id | Segments | Audio | Wall time | GPU-hours |
|---|---|---|---|---|---|
| Eval-10 | `20261124-2124_frontend_eval10_owsm_ctc` | 1849 | 10.22 h | 3.4 min | 0.057 |
| Test-B | `20261124-2115_frontend_testB_owsm_ctc` | 4417 | 24.32 h | 10.7 min | 0.178 |

Superseded decodes (kept under cache/frontend/superseded_manifest-v1/ and -v2/): `20261124-2041_frontend_eval10_owsm_ctc` and `20261124-2041_frontend_testB_owsm_ctc` (first
manifests), `20261124-2103_frontend_eval10_owsm_ctc` and `20261124-2103_frontend_testB_owsm_ctc` (aligned times, before the entity and clamping fixes), and `20261124-2117_frontend_eval10_owsm_ctc` (final
manifests, but started from a dirty tree, so its [code] line names no commit; moved to cache/frontend/superseded_dirty/
and decoded again: CLAUDE.md's freeze check counts a -dirty decode as changed).

## Cost

All seven decodes: 0.85 GPU-hours, each sharing the GPU with another decode, the alignment or vLLM (RTF about
0.007-0.008). No API cost.

## Problems and fixes

No run failed. The re-decodes come from manifest fixes found on dev and by the review (manifests step); the front
end refuses to append to a decode of another manifest (SHA-256 in <split>.meta.json), so each decode matches the
manifest it records.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124-2041_frontend_eval10_owsm_ctc__run.log` | `exp/20261124-2041_frontend_eval10_owsm_ctc/run.log` | 3 KB | - |
| `logs/20261124-2041_frontend_testB_owsm_ctc__run.log` | `exp/20261124-2041_frontend_testB_owsm_ctc/run.log` | 5 KB | - |
| `logs/20261124-2103_frontend_eval10_owsm_ctc__run.log` | `exp/20261124-2103_frontend_eval10_owsm_ctc/run.log` | 2 KB | - |
| `logs/20261124-2103_frontend_testB_owsm_ctc__run.log` | `exp/20261124-2103_frontend_testB_owsm_ctc/run.log` | 5 KB | - |
| `logs/20261124-2117_frontend_eval10_owsm_ctc__run.log` | `exp/20261124-2117_frontend_eval10_owsm_ctc/run.log` | 3 KB | - |
| `logs/20261124-2124_frontend_eval10_owsm_ctc__run.log` | `exp/20261124-2124_frontend_eval10_owsm_ctc/run.log` | 2 KB | - |
| `logs/20261124-2115_frontend_testB_owsm_ctc__run.log` | `exp/20261124-2115_frontend_testB_owsm_ctc/run.log` | 5 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Before the first test run after the freeze, check (CLAUDE.md, Test-set discipline) that these decodes came from the
frozen front end: their [code] commit is in the run logs above; `git diff --stat <commit> freeze-v1 -- asr/ data_prep/
configs/` must not show a change to a file the front end uses, or the split must be decoded again.
