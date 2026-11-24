# Earnings-21 manifests with aligned times for ConEC's untimed tokens

| Field | Value |
|---|---|
| Step | `20261124-2118_A_manifests` |
| Track | A |
| Status | done |
| Saved | 2026-11-24 21:18 UTC |
| Code | `092a6c5` |
| Runs | none |

## What was done

Wrote `data_prep/earnings21/build_manifests.py`, which cuts each call into segments from ConEC's word timestamps and
writes `data/earnings21/{dev,eval10,testB}.jsonl` (utt_id, call, speaker, t0, t1 with the 0.1 s pre-roll, reference
words and punctuation, entity spans with type and scoring group), and `data_prep/earnings21/align_untimed.py`. ConEC
gives no time to any token that carries punctuation and to some others: 117,364 of 362,747 tokens (32%), including
the first word of 43% of sentences and the last word of almost all. Placing them by duration guesses (v1) cut names
and sentence-final words at segment edges on dev, so align_untimed.py aligns every run of untimed tokens with
OWSM-CTC (CTC forced alignment over the call's buffered log-probabilities, pinned to the timed tokens on both sides).
Two adversarial review workflows (3 review lenses each, every finding re-checked by a refuting agent) audited the
builder and its output against the audio energy; their confirmed findings were fixed (below). Final rule: README's
sentence segmentation and same-speaker merging up to 29.5 s, cuts in the pause (at most 0.5 s before the next word,
at most 1.2 s after the last one), over-long units split at pauses, no entity ever cut, one entity per span.

## How to reproduce

```bash
/opt/p10/venvs/audio/bin/python -I data_prep/earnings21/align_untimed.py      # GPU, about 7 min for 44 calls
/opt/p10/venvs/audio/bin/python -I data_prep/earnings21/build_manifests.py     # CPU, about 20 s
```

## Results

Counts (no scores):

| Split | Calls | Segments (planning) | Core entities (planning, which counts duplicate ids) | fin / quarter / stop | Hours in windows |
|---|---|---|---|---|---|
| dev | 4 | 704 (688) | 1,011 (1,089) | 27 / 1 / 11 | 4.00 |
| Eval-10 | 11 | 1,849 (1,820) | 2,351 (2,466) | 62 / 12 / 37 | 10.22 |
| Test-B | 29 | 4,417 (4,314) | 5,459 (5,734) | 194 / 41 / 116 | 24.32 |

- Segments are +1.6 to +2.4% over planning (README: about 1-2%); no window is longer than 29.6 s.
- Alignment: 117,052 of the 117,364 untimed tokens aligned (99.7%; the rest are tags such as `<inaudible>`); on the
  timed tokens that pin each run, OWSM's alignment and ConEC's times differ by 50 ms median (p90 140 ms).
- Duplicate entities: ConEC kept Rev's original id beside its own re-tagged id on 471 spans (dev 79, Eval-10 115,
  Test-B 277), mostly with two different types; e21_split_counts.py counts both. The manifests keep one entity per
  span with ConEC's id and type (the id that Rev's own wer_tags lack) and list the dropped ids in `alt`.
- Dev boundary check with the OWSM front end (h0 against the reference after eval/metrics.norm):

| Manifest version | first ref word deleted | last ref word deleted | extra word before | extra word after | WER |
|---|---|---|---|---|---|
| v1: duration guesses for untimed tokens | 53 | 48 | 50 | 24 | 8.33% |
| v2: aligned times (= final windows, up to 15 edges moved by at most 0.06 s) | 56 | 14 | 17 | 19 | 7.84% |
| v4: v2 plus cuts at the quietest 10 ms of each pause | 58 | 17 | 13 | 14 | 7.94% |

  (v3, aligned starts 0.15 s before the CTC spike, scored 8.16% against 8.10% for v2 with the scoring of that time.)

## Cost

Alignment 436 s on the GPU (0.12 GPU-hours, shared with a decode); each manifest build about 20 s of CPU; the dev
decodes that compared versions are in the front-end steps. No API cost.

## Problems and fixes

- Untimed tokens (v1): sentence-initial names lost ("Joc, Chris Parkinson" decoded as ", Chris Parkinson"),
  sentence-final words pushed into the next window. Fixed by the alignment.
- Review findings fixed: ConEC end times of tokens without a start time were ignored; an untimed sentence of the next
  speaker ("Thanks, John.") joined the previous speaker's unit; windows kept up to 26 s of trailing audio (in one
  Test-B call, untranscribed sound): at most 1.2 s of pause is kept after a unit and units more than 3 s apart are not
  merged; aligned times are clamped between the ConEC-timed tokens around them; a unit with a long internal pause made
  the builder raise (now split at the pause); duplicate entity ids per span.
- Tried and dropped (dev WER): aligned starts 0.15 s before the CTC spike; cuts at the quietest point of each pause.
- Remaining at crosstalk: 2 Eval-10 tokens lie up to 20 ms outside their window (another speaker's word overlaps).
- Superseded manifests and decodes are kept under `data/earnings21/superseded_*` and `cache/frontend/superseded_*`.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_A_manifests.log` | `exp/worklogs/20261124_A_manifests.log` | 28 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

README and CLAUDE.md still quote the planning counts (1,089 / 2,466 / 5,734 core entities), which count duplicate
entity ids twice; the manifests count 1,011 / 2,351 / 5,459. Whether to update those numbers in the plan is the
user's call. Decode each split again after any change to the windows (the front end refuses to append to a decode of
another manifest).
