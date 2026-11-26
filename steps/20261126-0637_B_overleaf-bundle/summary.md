# Overleaf upload (report/overleaf.zip); title slide without the TA line

| Field | Value |
|---|---|
| Step | `20261126-0637_B_overleaf-bundle` |
| Track | B |
| Status | done |
| Saved | 2026-11-26 06:37 UTC |
| Code | `6f3782d` |
| Runs | none |

## What was done

The user approved the three content changes of the review step (`steps/20261126-0612_B_report-4pages`), which were
already in `fe8b382`:
- the Protocol says that the flow, the tools and the JSON contract stayed as planned, and names the variants that
  scored higher on dev;
- phi in Eq. (2) is the prompt, theta and tau;
- the RQ2 wording: the tools add the most accuracy, and the JSON contract costs the most.

This step then did three things (commit `6f3782d`):
- **Title slide.** Its TA line is gone, as in the report. The speaker note of slide 3 still mentions the TA's
  constraints in one sentence, like the report's introduction.
- **Overleaf upload.** `report/make_overleaf_zip.py` writes `report/overleaf.zip`, which `.gitignore` leaves out; the
  zip is never committed. It holds report.tex at its root (the main document), spconf.sty, the three `\input` tables
  and Fig. 1's PDF, read from report.tex itself. It checks that each file is tracked and unchanged, and fixes the file
  dates, so the same commit gives the same zip. It leaves out checkpoint/, the slides and their figures, requirements/,
  names.md, report.pdf and the scripts.
- **Checks.**
  - The unzipped files compile in a clean directory to the same text as `report/report.pdf`, so nothing is missing.
  - A read-only audit: every member is byte-identical to HEAD, and exactly one file has `\documentclass`.
  - The text files have no non-ASCII line, and fontspec appears only inside the `\ifXeTeX` block, which pdfLaTeX
    skips. spconf.sty then selects Times, Helvetica and Courier, the faces whose TeX Gyre clones the XeTeX build uses.

A local pdfLaTeX compile was not done. A workflow would have installed TinyTeX in user space under /opt/p10/tools and
compiled the zip with pdflatex, but the permission classifier denied it, so nothing was installed. The user compiles
the zip on Overleaf with pdfLaTeX instead, and Overleaf's line breaks may differ slightly from Tectonic's (XeTeX).

## How to reproduce

```bash
/opt/p10/venvs/plot/bin/python -I report/make_slides.py
python3 report/check_names.py
python3 report/make_overleaf_zip.py                      # -> report/overleaf.zip (git-ignored)
unzip -q report/overleaf.zip -d <new scratch dir>/src
cd <new scratch dir>/src && TECTONIC_CACHE_DIR=/opt/p10/tools/tectonic/cache /opt/p10/tools/tectonic/tectonic -X compile --outdir <new scratch dir>/out report.tex
python3 report/check_length.py <new scratch dir>/out/report.pdf
cmp <(pdftotext -layout <new scratch dir>/out/report.pdf -) <(pdftotext -layout report/report.pdf -)
# audit: git hash-object of each member against git rev-parse HEAD:report/<member>; git check-ignore -v report/overleaf.zip
```

## Results

No runs.
- `report/overleaf.zip`: 6 files, 36 KB. Main document: `report.tex`.
  - Members: report.tex, spconf.sty, tables/data.tex, tables/main.tex, tables/ablations.tex,
    figures/accuracy_worse_col.pdf.
  - The packed files are those of `9546813`; `6f3782d` changed only the slides and added the script.
- **XeTeX build of the unzipped files:** 5 pages, 3.94 pages of content, 0.63 pages of references, with text identical
  to `report/report.pdf`.
- **Audit:**
  - 6 of 6 members are identical to HEAD.
  - 1 file with `\documentclass`.
  - 0 non-ASCII lines.
  - 0 fontspec lines outside the XeTeX block.
  - The zip is ignored (`.gitignore:250`) and not tracked.
- **Slides:** 0 old codes (check_names.py). The title slide was rendered through LibreOffice and checked by eye.

## Cost

CPU only: seconds. No GPU-hours and no API dollars. The workflow was denied before any agent ran.

## Problems and fixes

- `rm -rf` of a scratch directory is blocked, so the build directories come from mktemp -d.
- The pdfLaTeX check workflow was denied by the permission classifier ("Undermining Oversight"). It would have had
  agents download and install TinyTeX. It was not retried, and nothing was installed by other means.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261126_B_overleaf-bundle.log` | `exp/worklogs/20261126_B_overleaf-bundle.log` | 1 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

- **Overleaf check.** The user uploads `report/overleaf.zip` to Overleaf (New Project > Upload Project) and compiles
  it with pdfLaTeX, main document `report.tex`. If the REFERENCES heading moves to page 5 or the references exceed one
  page, trim the text; about 7 lines are free under XeTeX.
- **After any report change:** commit first, then rerun `python3 report/make_overleaf_zip.py`. It refuses files that
  are uncommitted or modified.
- **Error analysis:** still waiting for the user's `final_label` column. Then fill Table 5, the text and slides 8 and
  9, and rebuild the zip.
- **Code footnote:** it stays while the user decides whether to make the repository public; delete it if the
  repository is not public at submission. Rerun `python3 -I analysis/scan_history.py` before making it public.
- **CPU-only instance:** do not start vLLM or the tool server, and run no GPU jobs. Installing a local pdfLaTeX
  (TinyTeX) needs the user's approval first.
- The project is due 2026-11-30.
