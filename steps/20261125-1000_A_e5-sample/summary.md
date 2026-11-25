# E5: stratified sample of 100 Eval-10 cases with pre-labels for review

| Field | Value |
|---|---|
| Step | `20261125-1000_A_e5-sample` |
| Track | A |
| Status | done |
| Saved | 2026-11-25 10:00 UTC |
| Code | `9e9e921` |
| Runs | none |

## What was done

E5 (README, Experiments) is split between this session and the user: here a stratified sample of 100 cases from the
default agent's Eval-10 run (20261125-0341_agent_eval10_agent_v3) was drawn, prepared for review and pre-labelled;
the user reviews every case and writes the final label. analysis/e5_sample.py draws the sample (seed 20261125, one case
per segment) and writes one JSON file per case with the reference, h0, the alternatives, every proposed edit with its
two checks and what it does alone, the tool calls and computed hints, and cuts each segment's audio. A workflow of 9
agents (wf_39fbb9fa-0b6) pre-labelled the cases from those files; analysis/e5_review.py writes cases.tsv and
review.html. All of it stays in exp/e5/ (reference text, tool results, ConEC content): nothing of it is committed.

## How to reproduce

```bash
/opt/p10/venvs/audio/bin/python -I analysis/e5_sample.py          # exp/e5/sample.json, cases/<id>.json, audio/<utt_id>.wav
# pre-labels: Workflow e5-prelabel (9 agents, one batch of cases each; result saved as exp/e5/prelabels.json)
/opt/p10/venvs/audio/bin/python -I analysis/e5_review.py          # exp/e5/cases.tsv, exp/e5/review.html
```

## Results

Strata of the sample (populations in the run in brackets):

| Stratum | Unit | Sampled (population) |
|---|---|---|
| harmful: a kept edit broke a core entity | segment | 15 (22) |
| harmful: the segment's WER got worse, no entity broken | segment | 15 (265) |
| missed: core entity wrong in h0 and in the final hypothesis | entity | 30 (652) |
| rejected by the evidence rule | proposed edit | 10 (630) |
| rejected by the CTC check (evidence rule passed) | proposed edit | 10 (287) |
| correct: core entity wrong in h0, right in the final hypothesis | entity | 20 (124) |

The harmful and rejected strata were split in two (not asked for, written in the files' headers): a uniform draw of 30
harmful segments would hold about 3 broken entities, and the two checks fail for different reasons.

Pre-labels (before the user's review): harmful: wrong choice 15, over-trusting Whisper 8, wrong location 4, injected
distractor 3; missed: missed error 12, wrong choice 6, no correct candidate 5, wrong location 3, loop or format
failure 2, wrongly rejected 1, over-trusting Whisper 1; rejected: rightly rejected 18, wrongly rejected 2; correct:
correct 20. Confidence: high 68, medium 29, low 3. A pattern to check in the review: most harmful "wrong choice" edits
copy a 5-best alternative that differs from h0 (allowed as evidence by the evidence rule) against the tool results.

Labels: the 7 E5 categories of README, plus correct, rightly rejected and wrongly rejected (the user's labels). A missed
entity whose right fix the agent proposed but a check removed is labelled wrongly rejected (the harness lost it).

Files in exp/e5/ (64 MB in all, 63 MB of it audio): sample.json, cases/ (100 JSON files), audio/ (100 WAV files,
16 kHz mono), prelabels.json, cases.tsv (5 '#' lines with the run, seed and strata, then a header and 100 rows of
18 columns; the last column, final_label, is empty), review.html (one block per case with an audio player).

## Cost

Sampling and audio 1 min (CPU); pre-label workflow 9 min (9 agents); review files seconds. No GPU, no API cost.

## Problems and fixes

A first version of e5_review.py had a syntax error in a nested f-string; the expression became a helper function.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125_A_e5-sample.log` | `exp/worklogs/20261125_A_e5-sample.log` | 1 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The user reviews the cases in exp/e5/review.html and fills final_label in exp/e5/cases.tsv; then the E5 counts and
examples go into the report (copy no reference text or entities into the repository).
