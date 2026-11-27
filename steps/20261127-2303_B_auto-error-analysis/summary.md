# Automatic error analysis replaces E5; report, slides and README updated

| Field | Value |
|---|---|
| Step | `20261127-2303_B_auto-error-analysis` |
| Track | B |
| Status | done |
| Saved | 2026-11-27 23:03 UTC |
| Code | `524dcb0` |
| Runs | none |

## What was done

On 2026-11-27 the user dropped E5, the hand-labelled error analysis, because there was no time for the manual review
(a plan change they approved). RQ3 is now answered by an automatic analysis of the default Agent's Eval-10 logs. It
uses deterministic rules only: no LLM labels and none of the E5 pre-labels in `exp/e5/`, which stays on the instance.

- **Analysis.** `analysis/auto_errors.py` reads the manifest, the front-end decode and Agent's
  `exp/20261125-0341_agent_eval10_agent_v3/outputs.jsonl`. It writes counts and shares only to
  `results/tables/auto_errors_eval10.{json,md}`. The rules are in its docstring:
  - Each proposed edit is applied alone to h0 and scored with `eval/metrics.py`. It is harmful (adds word errors or
    breaks a correct entity), helpful (otherwise removes errors or fixes an entity) or neutral. A helpful edit is
    exact when its edited region then matches the reference.
  - The origin of an edit's words is one of: deletes only; only words of h0; or new words, traced to the evidence
    groups whose texts contain them (Whisper, 5-best, word list, passages, two or more groups).
  - The script also counts word errors inside entity spans, edits that leave a word twice in a row, and the support
    for deletions.
  - Missed entities (wrong in h0 and in the output) get one cause each: a check rejected a fixing edit; the evidence
    offered the correct form but no proposed edit fixes the entity; or no evidence offered it.
  - Before writing, the script checks itself. The recomputed evidence rule matches the log for every edit, and every
    kept edit passed both checks. Each output is h0 with its kept edits. The entity, fix, break and worse-segment
    counts equal `metrics.json`.
- **Report** (`report/report.tex`):
  - Removed: the E5 sampling description, the Table 5 placeholder, the pre-labelling statement, the `\tbd` macro and
    xcolor.
  - Table 5 (`report/tables/errors.tex`, from `analysis/report_tables.py`) shows the kept edits by origin and effect,
    and the rejected edits by failed check.
  - The RQ3 paragraph combines these counts with HER, EBR, the segments made worse and Fig. 1. It says the counts are
    automatic and not hand labels.
  - Conclusion: RQ3 is scoped to Eval-10, the limitations say that no manual error analysis was done, and future work
    includes one.
  - To stay within 4 pages:
    - Fig. 1 is now 2.15 in tall.
    - The RQ1 clause on the separately scored ORG terms and the "w/o" sentence of the Fig. 1 caption were cut.
    - The cost, Test-B-entities, plan and future-work sentences were shortened.
- **Slides.**
  - Slide 8 is "When and why Agent makes a transcript worse". It shows a bar chart of the kept edits by origin
    (`report/figures/harm_sources_slide.png`, from `analysis/plot_figures.py slides`) and the counts.
  - Slide 4 lists the error analysis as automatic.
  - Slide 9 gives the RQ3 finding and adds a manual error analysis to future work.
  - Notes: slide 7 is now 40 s and slide 8 55 s; the deck still totals 420 s.
- **README.** The E5 row says "not done: not enough time", replaced by the automatic harm analysis. E5 is out of
  "Never cut", and the 11-28 timeline row says so too. `report/names.md` maps the error analysis to the new script.
- **Review.** A read-only workflow (`wf_8f8c773b-928`, 2 agents) audited the rules, recounted the key numbers with
  its own code (all matched), and checked the text against the counts and the user's requirements.
  - Its warnings were fixed: no Whisper "source" claim that the rule cannot support, "correct" renamed to "helpful"
    with an exact sub-count, the 38 rejected fixes split into 14 net improvements, and no "ignored / not used"
    wording.
  - Also fixed: the entity-span error count, the Eval-10 scope, the GPU-sharing wording, the split of rejected edits
    by check, and the docstring gaps.

## How to reproduce

```bash
# counts (CPU only; reads exp/, cache/ and data/ on the instance)
/opt/p10/venvs/llm/bin/python -I analysis/auto_errors.py      # exit 1 if a self-check fails
/opt/p10/venvs/llm/bin/python -I analysis/report_tables.py    # report/tables/*.tex, including errors.tex
/opt/p10/venvs/plot/bin/python -I analysis/plot_figures.py report slides
/opt/p10/venvs/plot/bin/python -I report/make_slides.py
# report (Tectonic, XeTeX); Overleaf compiles report.tex with pdfLaTeX
cd report && TECTONIC_CACHE_DIR=/opt/p10/tools/tectonic/cache /opt/p10/tools/tectonic/tectonic -X compile --outdir <scratch> report.tex && cd ..
cp <scratch>/report.pdf report/report.pdf
python3 report/check_length.py report/report.pdf
python3 report/check_names.py
python3 report/make_overleaf_zip.py                            # only committed, unchanged files; never commit the zip
```

## Results

Split Eval-10, Agent run `20261125-0341_agent_eval10_agent_v3`, counts from `analysis/auto_errors.py` at `b7394ca`
(`results/tables/auto_errors_eval10.json`). Each edit is applied alone to h0. These are not hand labels.

- **Edits.** 2,030 proposed: 1,113 kept, 917 rejected.
  - Kept: 358 harmful, 450 helpful (359 of them exact), 305 neutral.
  - The harmful ones add 379 word errors, 27 of them inside core-entity spans, and 23 break an entity. The helpful
    ones remove 512.
- **Kept edits by origin** (harmful / helpful / neutral; share harmful):

  | Origin | Harmful | Helpful | Neutral | Harmful share |
  |---|---|---|---|---|
  | Delete words only | 26 | 15 | 6 | 55% |
  | Only words of h0 | 105 | 63 | 72 | 44% |
  | New words in Whisper only | 35 | 65 | 60 | 22% |
  | New words in 5-best only | 78 | 41 | 66 | 42% |
  | New words in word list only | 44 | 22 | 27 | 47% |
  | New words in 2+ groups | 70 | 244 | 74 | 18% |

  - No kept edit takes its new words from the passages alone, and none has a word found in no evidence (the evidence
    rule excludes that).
  - 71% of the harmful edits (253 of 358) bring in no new word, or new words only from the 5-best or the word list.
  - 51 harmful edits leave a word twice in a row; all of them are in "only words of h0".
- **The user's example** (deleting fillers or repeated words after Whisper). Only 26 harmful edits just delete words:
  16 are backed by the 5-best alone, 4 by Whisper alone and 6 by both. 3 remove a repeated word. Fillers are not
  counted, because no deterministic rule can tell a filler; Whisper's normalizer already drops um, uh and hmm.
- **Rejected edits** (harmful / helpful (exact) / neutral):
  - evidence rule only: 187 / 44 (15) / 79;
  - CTC check only: 210 / 15 (7) / 62;
  - both checks: 288 / 8 (1) / 24.
  - Total: 685 harmful and 67 helpful (23 exact). 69 rejected edits bring in a word found in no evidence.
- **Missed core entities** (wrong in h0 and in the output): 652.
  - For 356 (55%), no evidence offers the correct form (11 of these have it in a 5-best alternative or a transcript,
    but no more often than h0).
  - For 258 (40%), the evidence offers it, but no proposed edit fixes the entity. Whisper offers it for 179 and the
    word list for 98. For 31, the right words were proposed in an edit that does not fix the entity; for 57, no edit
    was proposed in the segment.
  - For 38 (6%), a check rejected an edit that fixes the entity: the evidence rule 21, the CTC check 7, both 10.
    14 of these edits also lower the errors and break nothing.
- **Report length** (Tectonic, `report/report.pdf` from `b7394ca`): content 3.97 pages, with REFERENCES and its first
  entry on page 4; references 0.62 pages. The conclusion ends about 6 lines before the end of page 4. Old codes: 0
  in 7 sources.
- **Overleaf.** `report/overleaf.zip` was rebuilt from `524dcb0`: 7 files (now with `tables/errors.tex`), main
  document `report.tex`. Compiled from a clean folder, its text is identical to `report/report.pdf`.

## Cost

- CPU only: the analysis takes about 15 s and each compile a few seconds. No GPU-hours and no API dollars.
- The review workflow `wf_8f8c773b-928` ran 2 agents for 16.5 min and used 452k subagent tokens.

## Problems and fixes

- **First version of the rules.** It named an edit's "source" as the group that passes the evidence rule alone. For
  tool results that rule accepts words that h0 already has, so many "Whisper only" edits only reused h0's words
  (80 of 121 harmful ones). The rules now trace only the words that h0 lacks and put h0-only edits in their own row.
  - "Correct" became "helpful", with an exact sub-count.
  - "Lost a fixing edit" now gives the 14 net improvements.
  - "Not used / ignores" wording was replaced by what the rule decides: no proposed edit fixes the entity.
- **Length.** The new RQ3 text and table first pushed REFERENCES to page 5 (4.00 to 4.09 pages). They were cut back
  with the cuts listed under What was done. No result was removed except the ORG-terms clause.
- **pdfLaTeX not checked.** TinyTeX is not installed (the earlier install was denied), so only XeTeX was checked. The
  user checks the page count on Overleaf.
- **The worklog holds several iterations.** The copied log has every run of the script during this step. The last
  run, at `b7394ca`, gives the committed counts.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261127_B_auto-error-analysis.log` | `exp/worklogs/20261127_B_auto-error-analysis.log` | 25 KB | every analysis run of this step (counts only), the final checks and the zip build |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

- **CPU-only instance.** Do not start vLLM or the tool server, and run no GPU jobs.
- **Overleaf.** The user compiles `report/overleaf.zip` there with pdfLaTeX (main document `report.tex`).
  - If REFERENCES moves to page 5 or the conclusion spills over, trim and rebuild the zip after committing.
  - Candidate trims: the "Still open from our plan" sentence, then the parenthetical details of the RQ3 paragraph.
- **Code footnote.** Keep it only if the repository is public by submission. Rerun `python3 -I analysis/scan_history.py`
  before it goes public.
- **E5 scripts.** `analysis/e5_*.py` are no longer used and `exp/e5/` stays on the instance, as the user asked.
- Due 2026-11-30.
