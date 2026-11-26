# Final report rewritten to the course template (4 pages), descriptive names, review fixes

| Field | Value |
|---|---|
| Step | `20261126-0612_B_report-4pages` |
| Track | B |
| Status | done |
| Saved | 2026-11-26 06:12 UTC |
| Code | `fe8b382` |
| Runs | none |

## What was done

The course's final-report template and rubric arrived on 2026-11-26 (`report/requirements/11751_Course_Project_Template.pdf`,
committed unchanged in `7c17452`): at most 4 pages of content and 1 page of references, no appendix, a fixed section
layout, and a rubric in its Sec. 7. This step rewrote `report/report.tex` to that layout and renamed the systems and
experiments. A review workflow then checked the result, and its confirmed findings were fixed. Commits: `c334443`
(rewrite, names, checkers), `17be044` (notation), `fe8b382` (review fixes and the history scanner).

- **Layout.**
  - Abstract of 5 sentences and 5 index terms.
  - 1 Introduction, with the related work (16 references in its second paragraph), RQ1-3 and the main numbers.
  - 2 Problem formulation: the variables, the objective (Eq. 2), biasing (Eq. 3) and GER (Eq. 4) in math, and the
    keep rule (Eq. 5). Each character names one thing only.
  - 3 Method: Table 1 (tools), Algorithm 1, the harness and the fixed pipeline.
  - 4 Experiments:
    - 4.1 Datasets: 16 kHz, the segmentation rule, CTC alignment of ConEC's untimed tokens, the 471-span
      deduplication.
    - 4.2 Baselines.
    - 4.3 Setups.
    - 4.4 Results: main comparison, ablations, harm and cost, and the error analysis as placeholders.
  - 5 Conclusion.
- **Authors and code link.** The authors and e-mails follow the template. The TA line and the TA paragraph are gone;
  the TA's constraints are one sentence of the introduction. A footnote links the code repository.
- **Cuts (the user's order).**
  - The main-comparison dot plot is gone.
  - Behaviour and cost moved into the text.
  - The main table keeps accuracy, WER and harm; the entity types are one sentence.
  - The data table is smaller.
  - The error analysis is one small table and one example, both still placeholders.
  - Fig. 1 (accuracy against segments made worse) and the ablation table stay. Every figure is drawn by
    `analysis/plot_figures.py`.
- **Baseline WER in 4.2.** Baseline-ASR's WER (9.40% Eval-10, 8.85% Test-B) is compared with the ConEC paper's
  Earnings-21 baselines under the same normalizer: Whisper large 7.98%, an in-domain transducer 10.41%. A 9-agent
  workflow (`wf_fd47c767-d8f`) verified these in the papers. The Whisper paper's 9.7% (long-form, its own normalizer)
  was not used, and no OWSM paper reports Earnings-21.
- **Names (the user's mapping).** The report, the slides and their figures and tables use Baseline-ASR, Baseline-Qwen,
  Baseline-Gemini, Agent, Agent-Pipeline (CTC check only / full harness), Agent-NoTools, Agent-ASR, Agent-KB and Agent
  w/o evidence rule / CTC check / both checks / JSON contract. The experiments are the main comparison, the flow, tool
  and harness ablations, and the error analysis.
  - `report/names.md` maps each name to its code, config and run ids, and lists the development runs behind the
    report's dev numbers.
  - `configs/`, run ids, `results/`, `steps/`, README.md and CLAUDE.md keep the codes.
  - Report and slide figures now go to `report/figures/`. `results/figures/` stays as recorded.
- **Checkers.** `report/check_length.py` applies the length rule to a compiled PDF, measured with pdftotext -bbox.
  `report/check_names.py` searches report.tex, the tables, the PDF figures and every slide and note for an old code.
- **Review.** Workflow `wf_af57d745-327` had 4 reviewers (numbers, template requirements, method against the code,
  writing), each followed by an adversarial verifier. It returned 44 findings: 40 confirmed or partly confirmed, 4
  refuted. All 40 are fixed in `fe8b382`; where a verifier's corrected fix was shorter or more exact, that wording was
  used. The main fixes:
  - "Agent gains least on PERSON" was false: GPE and LOC gain less. It now says only +2.4 on PERSON.
  - The abstract, the RQ2 summary, the conclusion and slides 6 and 9 now give the direction of the JSON contract. The
    tools add the most accuracy (5.4 points) and the contract costs the most (4.4); before, the text only said
    "matter most".
  - The evidence rule is now a predicate epsilon(e) with the position check that the harness applies to deletions
    and to edits that bring in no new word. Eq. (5) and Algorithm 1 use it.
  - Algorithm 1 counts only new tool calls. phi is the prompt, theta and tau. The Protocol paragraph says that the
    flow, the tools and the JSON contract stayed as planned, although on dev Agent-Pipeline (full harness, 75.7%),
    Agent-KB (74.3%) and Agent w/o JSON contract (77.7%) scored higher than Agent (73.2%).
  - Agent-Pipeline and the baselines answer with a short reasoning and [s,t) edits, not under "the same JSON
    contract".
  - Smaller corrections:
    - merging joins only sentences of one speaker;
    - the six separately scored ORG terms are named;
    - the formatting clean-ups before Whisper's normalizer are stated;
    - verify takes the best case variant;
    - search_docs passages include participant entries;
    - the share of segments made worse is 15-16% (Eval-10 15.3%, Test-B 15.6%);
    - the sentence on planning counts is deleted;
    - title hyphens, "core-entity accuracy" throughout, and the Table 3 caption.
  - Refuted findings, left as they were: the GPU-sharing wording (it was replaced anyway by a more exact one from
    another finding), "lost ... to" as an idiom, "our plan", and "recognizer" in the abstract.
- **History scan.** `analysis/scan_history.py` scans every git blob and commit message for keys, forbidden files,
  ConEC word lists, passages and names, and reference text. It prints counts and paths only. The user asked for this
  before deciding whether to make the repository public.

## How to reproduce

```bash
# tables, figures and slides (CPU only)
/opt/p10/venvs/llm/bin/python -I analysis/report_tables.py
/opt/p10/venvs/plot/bin/python -I analysis/plot_figures.py report slides
/opt/p10/venvs/plot/bin/python -I report/make_slides.py
# report (Tectonic; Overleaf uses pdfLaTeX with report.tex as the main document)
cd report && TECTONIC_CACHE_DIR=/opt/p10/tools/tectonic/cache /opt/p10/tools/tectonic/tectonic -X compile --outdir <scratch> report.tex && cd ..
cp <scratch>/report.pdf report/report.pdf
# checks
python3 report/check_length.py report/report.pdf
python3 report/check_names.py
python3 -I analysis/scan_history.py
# slide layout check only (not committed)
/opt/p10/tools/libreoffice/root/opt/libreoffice26.8/program/soffice -env:UserInstallation=file://<scratch>/profile --headless --convert-to pdf --outdir <scratch> report/slides.pptx
```

## Results

No new runs. Every number in the report comes from `results/` and `steps/` through `analysis/report_tables.py` and
`analysis/plot_figures.py`, and the reviewers rechecked them against the source files.

- **Length** (`report/report.pdf`, `fe8b382`): 5 pages. Content is 3.94 pages, with REFERENCES on page 4; references
  take 0.63 pages. That leaves about 7 lines of room for the error-analysis text.
- **Names:** 0 old codes in 6 sources (report.tex, 3 tables, Fig. 1, slides and notes); 0 non-ASCII lines in
  report.tex, names.md and the tables.
- **History scan** after `fe8b382`: 115 commits, 494 distinct blobs, none over 1 MB.
  - Values of HF_TOKEN and GEMINI_API_KEY: 0. The only .env value found is HF_HOME, a path, in 27 blob versions of 9
    files.
  - Forbidden files (data/, cache/, models/, exp/, .env, audio, weights, outputs.jsonl): 0. Two names match the
    ConEC pattern, but both are our own files: `conec_stats.py` and a research note.
  - ConEC word-list runs: 0.
  - ConEC PDF 8-grams that are not also in the references: 2, both digit sequences.
  - ConEC participant names: 17 blob versions in 4 files (two tests and a manifest summary). Each of these names is
    also in the Earnings-21 references.
  - Reference-text 8-grams: 3 blob versions, all of `report/slides.pptx` (the approved slide-2 example).
  - Commit e-mails are all noreply. The only e-mail domains in files are spconf.sty's template addresses. The
    IPv4-like strings are package version numbers.

## Cost

- CPU only, on the m7i.xlarge: compiles and figure builds take seconds. No GPU-hours and no API dollars.
- Claude workflows:
  - `wf_fd47c767-d8f`, the published-WER search: 9 agents.
  - `wf_af57d745-327`, the review: 8 agents, 57 min, 1.81M subagent tokens.

## Problems and fixes

- **Too long at first.** The rewrite started at 4.33 pages of content. It reached 3.94 by compacting every section,
  one-line Table 1 rows, shorter captions, a one-line stop in Algorithm 1 and a 2.4 in tall Fig. 1.
- **Table numbering.** The main table came after the ablation table* and so got the wrong number. Defining it first
  fixed that.
- **Symbol clashes.** Several characters meant two things: Delta (Eq. 1 and the ablation table), c (confidences and
  McNemar counts), and W/w, P/P, N/n and H/h0. They were renamed, so each character now names one thing. The table
  now says "diff." and names the McNemar counts in words.
- **The review fixes cost lines.** Content first went to 3.97 pages. Shortening three paragraphs whose last line held
  one word brought it back to 3.94 with no content lost.
- **First history scan.** It counted HF_HOME as an .env "value". The scanner now reports by key name, and HF_TOKEN and
  GEMINI_API_KEY are counted separately (0).

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261126_B_report-4pages.log` | `exp/worklogs/20261126_B_report-4pages.log` | 5 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

- **CPU-only instance.** The instance is a CPU-only m7i.xlarge: do not start vLLM or the tool server, and run no GPU jobs.
- **Error analysis.** It waits for the user's `final_label` column in `exp/e5/cases.tsv`. Then:
  - run `analysis/e5_results.py` (it exits 2 while labels are missing);
  - replace the placeholder Table 5 with `\input{tables/e5}`;
  - write the findings, one example and the RQ3 clause of the conclusion. The example uses the Earnings-21
    reference and system outputs only, never ConEC lists, PDFs or names;
  - fill slide 8 and the red item of slide 9 in `report/make_slides.py`;
  - recompile and rerun both checkers. About 7 lines are free. If more room is needed, first drop the "w/o"
    sentence of the Fig. 1 caption.
- **Code footnote.** Keep it only if the repository is public by submission; otherwise delete it. Rerun
  `python3 -I analysis/scan_history.py` right before making the repository public.
- **Overleaf.** Compile there with pdfLaTeX (main document `report.tex`), then run `report/check_length.py` on that
  PDF too.
- **Slides.** The title slide still names the TA. The user said the slides are not affected by the report's author
  rule.
- Due 2026-11-30.
