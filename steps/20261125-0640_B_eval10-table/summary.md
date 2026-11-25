# Eval-10 results: E1-E4 table

| Field | Value |
|---|---|
| Step | `20261125-0640_B_eval10-table` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 06:40 UTC |
| Code | `87e9daa` |
| Runs | none |

## What was done

All 9 frozen configurations ran once on Eval-10 through scripts/test_queue.sh (at most 3 at a time; each started
after the FROZEN check; none crashed or was resumed; every run.log ends in [exit] 0). This step collects them into one
table with analysis/eval_table.py: E2 (a) in both readings (README's CTC check only, the run's own, and the full
harness of (b), to compare the flows alone) and E4's variants without the evidence rule, without the CTC check and
without both, rebuilt from the default agent's logged per-edit checks at its tau of -15. Each run has its own step.

## How to reproduce

```bash
tmux new-window -d -t jobs -n queue-eval10 "scripts/test_queue.sh eval10 3 b0:b0 agent:agent_v3 b1f:b1f b1q:b1q agent:agent_fixed agent:agent_e4_nocontract agent:agent_e3_asr agent:agent_e3_kb agent:agent_e3_none 2>&1 | tee -a exp/worklogs/20261125_B_queue-eval10.log; exec bash"
/opt/p10/venvs/llm/bin/python -I analysis/eval_table.py eval10 "B0 (E1)=20261125-0340_b0_eval10_b0" ... "E4 without the output contract=20261125-0401_agent_eval10_agent_e4_nocontract"   # rows as in the table
```

## Results

Eval-10, 1,849 segments, 2,351 core entities (frozen code freeze-v1 = f985873; later [code] commits add only steps/
and analysis/). Harmful edit rate = segments worse / segments whose WER changed; entity break rate = core entities
correct in h0 and wrong after the edits / core entities correct in h0.

| System | run_id | Core entity acc | Fixed / broken | WER | Entity WER | Segments better / worse | Harmful edit rate | Entity break rate | Tool calls / seg | Latency / seg | API $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 (E1) | `20261125-0340_b0_eval10_b0` | 66.99% (1,575) | 0 / 0 | 9.40% | 29.35% | 0 / 0 | - | 0.00% | 0.00 | 0.0 s | 0.00 |
| B1-Q (E1) | `20261125-0343_b1q_eval10_b1q` | 68.23% (1,604) | 107 / 78 | 9.75% | 28.36% | 337 / 551 | 62.05% | 4.95% | 0.00 | 7.1 s | 0.00 |
| B1-F (E1) | `20261125-0342_b1f_eval10_b1f` | 87.32% (2,053) | 489 / 11 | 8.36% | 11.28% | 630 / 51 | 7.49% | 0.70% | 0.00 | 4.8 s | 4.47 |
| Agent: ReAct v3, full harness (E1; E2 (b); E3 both; E4 budget 8) | `20261125-0341_agent_eval10_agent_v3` | 71.20% (1,674) | 124 / 25 | 9.27% | 25.64% | 371 / 283 | 43.27% | 1.59% | 4.32 | 63.4 s | 0.00 |
| E2 (a) fixed pipeline, CTC check only (README) | `20261125-0357_agent_eval10_agent_fixed` | 73.97% (1,739) | 195 / 31 | 9.15% | 23.32% | 465 / 310 | 40.00% | 1.97% | 5.57 | 54.8 s | 0.00 |
| E2 (a) fixed pipeline, full harness (as (b)) | `20261125-0357_agent_eval10_agent_fixed` (full) | 73.71% (1,733) | 185 / 27 | 9.11% | 23.65% | 456 / 273 | 37.45% | 1.71% | 5.57 | 54.8 s | 0.00 |
| E3 no tools | `20261125-0546_agent_eval10_agent_e3_none` | 65.76% (1,546) | 50 / 79 | 9.62% | 30.25% | 265 / 423 | 61.48% | 5.02% | 0.00 | 5.6 s | 0.00 |
| E3 ASR tools only | `20261125-0543_agent_eval10_agent_e3_asr` | 70.06% (1,647) | 100 / 28 | 9.29% | 26.73% | 287 / 212 | 42.48% | 1.78% | 4.23 | 27.2 s | 0.00 |
| E3 knowledge tools only | `20261125-0545_agent_eval10_agent_e3_kb` | 71.59% (1,683) | 123 / 15 | 9.41% | 25.51% | 269 / 283 | 51.27% | 0.95% | 3.85 | 26.9 s | 0.00 |
| E4 without the evidence rule | `20261125-0341_agent_eval10_agent_v3` (noev) | 71.50% (1,681) | 145 / 39 | 9.46% | 25.34% | 380 / 416 | 52.26% | 2.48% | 4.32 | 63.4 s | 0.00 |
| E4 without the CTC check | `20261125-0341_agent_eval10_agent_v3` (noctc) | 71.16% (1,673) | 131 / 33 | 9.60% | 25.74% | 361 / 434 | 54.59% | 2.10% | 4.32 | 63.4 s | 0.00 |
| E4 without both checks | `20261125-0341_agent_eval10_agent_v3` (none) | 70.27% (1,652) | 163 / 86 | 10.69% | 26.80% | 354 / 725 | 67.19% | 5.46% | 4.32 | 63.4 s | 0.00 |
| E4 without the output contract | `20261125-0401_agent_eval10_agent_e4_nocontract` | 75.58% (1,777) | 252 / 50 | 8.96% | 21.39% | 627 / 403 | 39.13% | 3.17% | 4.31 | 52.8 s | 0.00 |

- E1: the agent (71.20%) beats B0 (+99 entities) and B1-Q (68.23%), with a slightly lower WER than B0 (9.27% vs
  9.40%), but stays far below B1-F (87.32%, WER 8.36%, 51 segments worse).
- E2: the fixed pipeline (a) is ahead of ReAct (b) by 2.8 points as README defines it and by 2.5 points with the same
  harness as (b): the flow difference is not the harness's. Same direction as on dev (75.67% vs 73.19%).
- E3: without tools the agent is below B0 (65.76%, 79 entities broken); the knowledge tools give most of the gain
  (71.59%), the ASR tools less (70.06%), and both together (71.20%) are not better than the knowledge tools alone.
- E4: the evidence rule and the CTC check hardly move entity accuracy (-0.3 to +0.9 points without them) but control
  harm: without both, 725 segments get worse instead of 283 and WER rises to 10.69%. Without the output contract the
  agent is the best Qwen system (75.58%, WER 8.96%) but makes 403 segments worse. All four findings repeat the dev
  results.
- Significance (paired bootstrap over calls, McNemar on entities) comes with analysis/stats.py (Saturday).

## Cost

Queue 03:40-06:37 (2.9 h wall, 3 runs at a time on the one L40S: about 3 GPU-hours, shared by vLLM and the tool
server). Per run: B0 5 s, B1-Q 13.8 min, B1-F 18.6 min, agent v3 123 min, E2 (a) 106 min, E4 without the contract 102
min, E3 none 11 min, ASR 53 min, knowledge 52 min. Gemini: $4.47 (B1-F); total so far $10.95.

## Problems and fixes

None: no crash, no resume, 1 retried Gemini 503 (B1-F), no other retries.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125_B_queue-eval10.log` | `exp/worklogs/20261125_B_queue-eval10.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Test-B for E1's 4 configurations (b0, b1q, b1f, agent_v3) started at 06:37 in the same way (stretch goal, approved;
stop and ask before Gemini passes $40). Then statistics, tables and figures in analysis/, and E5.
