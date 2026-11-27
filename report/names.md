# Names in the report and the slides

The report (`report/report.tex`), the slides (`report/slides.pptx`) and the figures and tables they show give each
system and experiment a descriptive name. `configs/`, run ids, `results/`, `steps/`, `README.md` and `CLAUDE.md` keep
the plan's codes (B0, E2 (a), ...): `configs/` is inside the freeze check, and run ids must match the step records.
This file maps the names to the codes, configs and runs.

## Systems

All test runs are frozen configurations (tag `freeze-v1`), each run once.

| Name in the report | Code in the plan and in `results/` | Config | Eval-10 run | Test-B run |
|---|---|---|---|---|
| Baseline-ASR | B0 | `configs/b0.yaml` | `20261125-0340_b0_eval10_b0` | `20261125-0637_b0_testB_b0` |
| Baseline-Qwen | B1-Q | `configs/b1q.yaml` | `20261125-0343_b1q_eval10_b1q` | `20261125-0641_b1q_testB_b1q` |
| Baseline-Gemini | B1-F | `configs/b1f.yaml` | `20261125-0342_b1f_eval10_b1f` | `20261125-0639_b1f_testB_b1f` |
| Agent | the default agent: ReAct, 5 tools, full harness, budget 8 (also E2 (b), E3 with both tool groups, E4's full harness) | `configs/agent_v3.yaml` | `20261125-0341_agent_eval10_agent_v3` | `20261125-0638_agent_testB_agent_v3` |
| Agent-Pipeline, CTC check only | E2 (a), as run | `configs/agent_fixed.yaml` | `20261125-0357_agent_eval10_agent_fixed` | - |
| Agent-Pipeline, full harness | E2 (a) with the evidence rule added, rescored | `configs/agent_fixed.yaml` | `20261125-0357_agent_eval10_agent_fixed:full` | - |
| Agent-NoTools | E3, no tools (`E3 none`) | `configs/agent_e3_none.yaml` | `20261125-0546_agent_eval10_agent_e3_none` | - |
| Agent-ASR | E3, ASR tools only (`E3 ASR`) | `configs/agent_e3_asr.yaml` | `20261125-0543_agent_eval10_agent_e3_asr` | - |
| Agent-KB | E3, knowledge tools only (`E3 knowledge`) | `configs/agent_e3_kb.yaml` | `20261125-0545_agent_eval10_agent_e3_kb` | - |
| Agent w/o evidence rule | E4 without the evidence rule, rescored | none | `20261125-0341_agent_eval10_agent_v3:noev` | - |
| Agent w/o CTC check | E4 without the CTC check, rescored | none | `20261125-0341_agent_eval10_agent_v3:noctc` | - |
| Agent w/o both checks | E4 without both checks, rescored | none | `20261125-0341_agent_eval10_agent_v3:none` | - |
| Agent w/o JSON contract | E4 without the output contract (`E4 no contract`) | `configs/agent_e4_nocontract.yaml` | `20261125-0401_agent_eval10_agent_e4_nocontract` | - |

- A suffix (`:full`, `:noev`, `:noctc`, `:none`) marks a run rescored from its logged checks, as named in the `systems`
  field of `results/tables/significance_eval10.json` (`analysis/stats.py`) and in `analysis/figures_data.py`.
- The keys inside `results/tables/` stay the codes: `b0`, `e2a_ctc`, ... in `figures_data.json`; `B0`,
  `E2 (a) CTC only`, ... in `significance_*.json`.

Development runs behind the report's development numbers:

| Report | Run(s) | Step |
|---|---|---|
| theta swept with Baseline-Qwen | `20261124-2317_b1q_dev_b1q-theta{0.3,0.5,0.7,0.9}` | `steps/20261124-2347_B_b1-tuning-dev` |
| Baseline-Gemini thinking budget 0 vs 4,096 | `20261124-2331_b1f_dev_b1f`, `20261124-2332_b1f_dev_b1f-thinkingbudget4096` | `steps/20261124-2347_B_b1-tuning-dev` |
| ReAct prompt v1 71.8%, v3 73.2%; Agent-Pipeline with the full harness 75.7% (all at tau -15) | `20261124-2236_agent_dev_agent_v1`, `20261124-2356_agent_dev_agent_v3`, `20261124-2357_agent_dev_agent_fixed` | `steps/20261125-0039_B_agent-prompt-dev` |
| Agent-KB 74.3% (tau -15) | `20261125-0038_agent_dev_agent_e3_kb` | `steps/20261125-0114_A_e3-tools-v3-dev` |
| Agent w/o JSON contract 77.7% (tau -15) | `20261125-0038_agent_dev_agent_e4_nocontract` | `steps/20261125-0114_B_e4-harness-dev` |

## Experiments

| Name in the report | Code |
|---|---|
| main comparison | E1 |
| flow ablation | E2: Agent-Pipeline, code (a), against Agent's ReAct flow, code (b) |
| tool ablation | E3 |
| harness ablation | E4 |
| error analysis | replaces E5, which was not done: counted automatically from Agent's Eval-10 logs (`analysis/auto_errors.py`, `results/tables/auto_errors_eval10.json`). The E5 scripts (`analysis/e5_sample.py`, `analysis/e5_review.py`, `analysis/e5_results.py`) are no longer used. |

## Terms

| Report | README |
|---|---|
| JSON contract | output contract |
| CTC check | acoustic check (CTC check) |
| evidence rule | evidence rule |

## Where the names are set

- `analysis/report_tables.py` (`MAIN`, the rows of `ablation_table` and `errors_table`) writes
  `report/tables/{main,ablations,data,errors}.tex`.
- `analysis/plot_figures.py` (`NAME`, `POINT_LABEL`, `E1_ORDER`, `GROUP_NAMES`) draws the report and slide figures into
  `report/figures/`. Its screen figures in `results/figures/` keep the codes, as recorded in the steps. The older
  report and slide versions there (`*_col.pdf`, `*_slide.png`, from `ed5ac92`) are no longer used.
- `report/make_slides.py` holds the slide texts and speaker notes.
- `report/check_names.py` searches `report.tex`, `report/tables/`, the PDF figures and every slide and note for the old
  codes; the PNG figures are checked by eye.
