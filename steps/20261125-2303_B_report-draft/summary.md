# Final report draft (all but E5) and presentation slides

| Field | Value |
|---|---|
| Step | `20261125-2303_B_report-draft` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 23:03 UTC |
| Code | `ed5ac92` |
| Runs | none |

## What was done

Wrote the final report and the 7-minute slides, following the outline the user approved on 2026-11-25. Everything is
done except the E5 results.
- **Report**: report/report.tex builds on the checkpoint report, which a50c0a8 committed unchanged to
  report/checkpoint/, and keeps its spconf template and style.
  - report/ holds everything Overleaf needs: report.tex, spconf.sty, figures/ and tables/. The bibliography is inline,
    so no bibtex run is needed. The compiled report.pdf is committed too.
  - The content ends on page 5 (6-page limit, references excluded), with room left for E5.
  - The local build uses Tectonic (XeTeX). spconf asks for Times (ptm), which XeTeX cannot load, so report.tex loads
    TeX Gyre Termes, Heros and Cursor in an `\ifXeTeX` block. pdfLaTeX (Overleaf) skips that block and uses Times
    itself.
- **Numbers**: all come from results/ and steps/ through scripts.
  - analysis/report_tables.py writes the LaTeX tables report/tables/{data,e1,ablations,cost}.tex from
    results/tables/. It computes HER, EBR and per-type accuracy from integer counts, which figures_data.json now also
    stores, because the stored rates were already rounded.
  - analysis/stats.py has a new --out option and saved the paired tests as
    results/tables/significance_{eval10,testB}.{json,md}. They are identical to the eval10-stats and testb-table
    steps, plus two new pairs: B0 against E2 (a) and B0 against E4 without the contract.
  - analysis/plot_figures.py draws new versions of the figures (the screen versions are unchanged): one-column PDFs
    for the report, e1_main_col and accuracy_worse_col, and slide PNGs at 13-16 pt, e1_main_slide,
    ablations_delta_slide (paired differences from the default agent) and accuracy_worse_slide.
- **Slides**: report/slides.pptx is built by report/make_slides.py with python-pptx 1.0.2, installed in the plot env
  and recorded in analysis/requirements-plot.txt; envs/*.txt are unchanged.
  - 9 slides, 16:9 (Widescreen). Text is in editable text boxes, the data table is a native table and the system
    diagram is native shapes.
  - Plots are the PNGs from results/figures/. Speaker notes give each slide's talking points and seconds, 420 s in all.
  - Slide 2's example is one Eval-10 sentence: the Earnings-21 reference, the OWSM-CTC output and the agent's output.
    No ConEC word-list, PDF or participant text appears in the report or the slides.
- **E5**: it keeps red placeholders (Sec. 5, Table 6, slide 8, the RQ3 lines) until the user's review.
  analysis/e5_results.py will turn the final labels into counts, Table 6 and the slide figure. It refuses to run while
  any final_label is empty.
- **Review**: two workflows checked the draft.
  - The first (wf_8a192937-4d7, 8 readers) collected file:line facts about the code, data, evaluation and run history
    for the method and setup sections.
  - The second (wf_2b6eba8d-2a6, 4 lenses: numbers, requirements and data safety, writing and rubric, slides; three
    of them adversarially verified) found 55 issues, under Problems and fixes. All confirmed ones were fixed, except
    the ones listed there as decisions left to the user.

## How to reproduce

```bash
uv pip install --python /opt/p10/venvs/plot/bin/python python-pptx
uv pip freeze --python /opt/p10/venvs/plot/bin/python > analysis/requirements-plot.txt
/opt/p10/venvs/llm/bin/python -I analysis/stats.py eval10 --system "B0=20261125-0340_b0_eval10_b0" ... --pair "B0>Agent" ... --out results/tables/significance_eval10   # systems and pairs as in steps/20261125-0743_B_eval10-stats, plus B0>E2 (a) CTC only and B0>E4 no contract
/opt/p10/venvs/llm/bin/python -I analysis/stats.py testB --system "B0=20261125-0637_b0_testB_b0" ... --out results/tables/significance_testB   # as in steps/20261125-0909_B_testb-table
/opt/p10/venvs/llm/bin/python -I analysis/figures_data.py         # now also stores per-type counts and h0_correct
/opt/p10/venvs/plot/bin/python -I analysis/plot_figures.py report slides
cp results/figures/e1_main_col.pdf results/figures/accuracy_worse_col.pdf report/figures/
/opt/p10/venvs/llm/bin/python -I analysis/report_tables.py        # report/tables/*.tex
cd report && TECTONIC_CACHE_DIR=/opt/p10/tools/tectonic/cache /opt/p10/tools/tectonic/tectonic -X compile --outdir <scratch> report.tex && cd ..
/opt/p10/venvs/plot/bin/python -I report/make_slides.py           # report/slides.pptx
/opt/p10/tools/libreoffice/root/opt/libreoffice26.8/program/soffice -env:UserInstallation=file://<scratch>/profile --headless --convert-to pdf --outdir <scratch> report/slides.pptx   # layout check only
```

Tools installed without sudo, all on the EBS root disk:
- Tectonic 0.17.0, the static musl build from GitHub, in /opt/p10/tools/tectonic/, with its cache under
  /opt/p10/tools/tectonic/cache.
- LibreOffice 26.8.3, the official deb bundle from download.documentfoundation.org, SHA-256 checked against the
  published one and unpacked with dpkg-deb -x into /opt/p10/tools/libreoffice/root (738 MB). It is used only to
  render the slides for checking.
- The Carlito font (metric-compatible with Calibri) in ~/.local/share/fonts.

## Results

Report numbers. They come from results/tables/ and the significance files; Test-B scores are allowed after freeze-v1.
- E1 on Eval-10 (2,351 core entities, 11 calls): B0 67.0%, B1-Q 68.2%, B1-F 87.3%, agent 71.2%.
  - The agent is +4.2 points over B0 (paired 95% CI [+2.7, +5.8], McNemar p = 5.7e-17).
  - Test-B (5,457 entities, 29 calls): +3.3 points [+2.5, +4.1].
- E2: fixed pipeline +2.8 (CTC check only) and +2.5 (full harness) over ReAct.
- E3: no tools −5.4, ASR tools only −1.1, knowledge tools only +0.4 (n.s.).
- E4: removing both checks −0.9 points, WER +1.42, 725 segments worse instead of 283. Removing the output contract
  +4.4 points, breaking 50 entities instead of 25.

Page and slide checks:
- The report compiles to 6 pages, with the references starting on page 5 (TeX Gyre fonts). It has no overfull box,
  no undefined reference, and only ASCII source.
- The slides are 9, with 420 s of notes. Every slide was rendered through LibreOffice and looked at.

## Cost

About 1.5 h of wall time on the CPU-only m7i.xlarge. No GPU and no API cost. The two workflows used 15 agents: 8 fact
readers (about 45 min) and 7 review agents (about 45 min).

Project totals for the report, recorded here because no other step has them:
- The g6e.2xlarge ran from 2026-11-24 19:47 UTC (boot) to 2026-11-25 21:27 UTC (last journal entry before the switch):
  25.67 h, $57.49 at $2.24/h.
- The test queues used 2.95 h (Eval-10) and 2.50 h (Test-B) of it.
- Gemini cost $21.96 in all: $6.48 dev, $4.47 Eval-10, $11.00 Test-B (rounded per run).

## Problems and fixes

- LibreOffice's AppImage mirror (appimages.libreitalia.org) did not answer. The official deb bundle unpacked without
  installing works instead.
- Tectonic is XeTeX, so the spconf Times fonts silently fell back to Latin Modern, which spaces text differently from
  Overleaf's pdfLaTeX. Fixed with the TeX Gyre block (above).
- Review fixes, all applied:
  - **Numbers**:
    - Double rounding of stored rates made 5 table cells 0.1 off. They are now computed from counts.
    - Test-B interval upper bound: +4.1, not +4.2.
    - The tau sentence now says which runs it was tuned on, and that prompt v3 would gain 0.5 points at −25.
    - "a budget of 4,096 thinking tokens".
    - Development Gemini cost: about $6.5. Latency range: 32–63 s.
    - Entity WER and the separately scored terms are now reported.
  - **Claims**:
    - The B1-Q/B1-F gap is attributed to the model's use of the word list or to its prior knowledge of the names.
      Possible pretraining exposure is added to the limitations.
    - The checks also prevent entity breaks: 25 instead of 86.
    - The ASR tools lower WER on top of the knowledge tools.
    - RQ2: the tools and the output contract matter most, since their intervals overlap.
    - The fixed pipeline's gain is 2.5–2.8 points.
    - "Fairly safe" is gone.
    - GER can supply a missing word only from the model's own knowledge.
  - **Terms**: "CTC check" and "output contract" are defined and used consistently; Eval-10 is defined at first use;
    the evidence rule is split into short sentences, as worded in the README.
  - **Slides**:
    - The ablation plot now shows paired differences instead of unpaired per-system intervals.
    - Prior work is on slide 2.
    - Colors: orange marks errors only, the agent is blue and Test-B is green.
    - Slide titles now state their message.
    - The deck metadata is 16:9 with the right title and authors.
- Left to the user:
  - **Authorship**: "Equal contributions" for Jim Zhou was kept as the user instructed, although two reviewers
    questioned it.
  - **Page limit**: the course template's own rubric says 4 pages plus references. The report follows the user's
    6 pages, and its content currently ends on page 5.
  - **Code link**: not added, because the repository's visibility is not known.

## Next

- **Do not start the services**: the instance has been a CPU-only m7i.xlarge since 2026-11-25 21:35 UTC, and all GPU
  work is done.
  - Do not start vLLM or the tool server, and run nothing that needs a GPU.
  - The service curls at CLAUDE.md's session start fail on purpose.
  - The analysis/ scripts, the plot env, Tectonic and the unpacked LibreOffice all run on the CPU.
- **E5**: the user reviews exp/e5/review.html and fills final_label in exp/e5/cases.tsv. Then:
  1. Run `/opt/p10/venvs/plot/bin/python -I analysis/e5_results.py`.
  2. Replace Table 6 in report.tex with `\input{tables/e5}`.
  3. Write Section 5's findings, with one or two short examples from the Earnings-21 reference and the system output
     only, and the RQ3 sentence of the conclusion.
  4. Replace slide 8's placeholder with results/figures/e5_labels_slide.png and the findings, and the red item on
     slide 9.
  5. Recompile, check that the content before REFERENCES stays within 6 pages, and copy the PDF to
     report/report.pdf.
- **Before submission**: compile once on Overleaf with pdfLaTeX and set report.tex as the main document, because
  checkpoint/ holds .tex files too. Then check the page count there.
