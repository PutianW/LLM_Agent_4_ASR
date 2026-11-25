# Figures and tables for the report; Test-B's 5,457 scored entities

| Field | Value |
|---|---|
| Step | `20261125-1001_B_figures` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 10:01 UTC |
| Code | `3c63bc5` |
| Runs | none |

## What was done

Made the report's figures and number tables from the frozen test runs (README timeline, Saturday: statistics,
tables, figures), and found why Test-B is scored on 5,457 core entities while its manifest has 5,459.
analysis/figures_data.py (llm env) scores every system and variant once, with 95% bootstrap intervals over calls
(10,000 resamples, seed 0) for core entity accuracy and WER, and writes results/tables/; analysis/plot_figures.py draws
results/figures/ from results/tables/figures_data.json. matplotlib is in a new, separate env /opt/p10/venvs/plot
(uv, Python 3.12 from /opt/p10/python; packages in analysis/requirements-plot.txt), so that envs/*.txt, which the
FROZEN check covers, stay as frozen.

## How to reproduce

```bash
uv venv --python 3.12 /opt/p10/venvs/plot && uv pip install --python /opt/p10/venvs/plot/bin/python matplotlib numpy
uv pip freeze --python /opt/p10/venvs/plot/bin/python > analysis/requirements-plot.txt
/opt/p10/venvs/llm/bin/python -I analysis/figures_data.py      # results/tables/
/opt/p10/venvs/plot/bin/python -I analysis/plot_figures.py      # results/figures/
```

## Results

Tables (results/tables/, Markdown and CSV):
- main_eval10, main_testB: every system with core entity accuracy and WER [95% CI over calls], entity WER, entities
  fixed / broken, segments better / worse, harmful edit rate, entity break rate. E.g. Eval-10: B0 66.99 [62.00, 71.51],
  agent 71.20 [66.48, 74.95], B1-F 87.32 [84.17, 90.14]; Test-B: B0 64.87 [60.94, 68.76], agent 68.19
  [64.15, 72.03], B1-F 84.63 [81.13, 87.53]. (Per-system intervals overlap, the paired tests of the stats steps do not.)
- entity_types: accuracy by type (PERSON, ORG, GPE, LOC, PRODUCT, with their counts) and for the separately scored
  financial terms and quarters. Most of every system's gain is on PERSON, ORG and PRODUCT; GPE and LOC start near 90%.
- behaviour_cost: per run tool calls, prompt / completion / thought tokens and latency per segment, wall time,
  tool-server GPU time, API dollars, with notes: tool-server GPU time counts the agent's own computed tool calls only
  (not the harness's CTC-check verify calls, not vLLM); the runs of a split overlapped (3 at a time), so the GPU time of
  the queues was 2.95 h (Eval-10) and 2.50 h (Test-B) on one L40S.
- figures_data.json: what the figures draw.
Figures (results/figures/, PNG at 200 dpi and PDF, 584 KB in all):
- e1_main: core entity accuracy of B0, B1-Q, the agent and B1-F on Eval-10 and Test-B with 95% intervals.
- ablations_eval10: E2, E3 and E4 on Eval-10, entity accuracy (top) and WER (bottom), the default agent marked, B0 as
  a reference line.
- accuracy_harm_eval10: entity accuracy against segments made worse and against the harmful edit rate.
Colors are the dataviz reference palette's slots 1-3 (documented as passing every pair of its colorblind and
normal-vision checks); its validator script needs node, which the instance does not have, so it was not run. Every
figure was rendered and looked at; label positions were set by hand to avoid overlaps.

Test-B's scored entities: the Test-B manifest has 5,459 core entities, and every system is scored on 5,457
(entities_empty_after_norm = 2 in each Test-B metrics.json). Both are one-word entities that keep no normalized token
of their own in context: Whisper's EnglishTextNormalizer works across words, so a PRODUCT entity that is a spelled-out
number next to another number word becomes part of one digit token, and an ORG entity whose word is the name of the
plus sign becomes '+' glued to the next word. eval/metrics.ref_norm gives such an entity no span (README, Metrics:
entity spans are mapped through the normalizer) and score_run counts it as empty, not as wrong, for every system alike.
Dev (1,011) and Eval-10 (2,351) have none. For the record: e21_split_counts.py's 5,734 for Test-B counts both entity ids
of the spans ConEC re-tagged; the manifests keep one id per span (5,459), and the scorer drops the 2 empty ones.

## Cost

Plot env install under a minute; figures_data.py about 4 minutes of CPU (17 systems and variants, bootstraps);
plot_figures.py seconds. No GPU, no API cost.

## Problems and fixes

matplotlib was in neither env; a separate plot env avoids changing the frozen envs/*.txt. The first drawings had a
legend over the B1-F row (E1) and overlapping point labels (accuracy against harm); fixed after looking at them.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125_B_figures.log` | `exp/worklogs/20261125_B_figures.log` | 629 B | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Report and poster (report/). The figures redraw without the GPU from results/tables/figures_data.json; the tables
need exp/ (outputs.jsonl) and the llm env, both on the EBS volume.
