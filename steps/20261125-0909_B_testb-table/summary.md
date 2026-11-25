# Test-B results: E1 table and significance tests

| Field | Value |
|---|---|
| Step | `20261125-0909_B_testb-table` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 09:09 UTC |
| Code | `bdf99e0` |
| Runs | none |

## What was done

Test-B is a stretch goal, approved by the user once every Eval-10 run had ended without a crash. E1's four frozen
configurations (b0, b1q, b1f, agent_v3) ran once on Test-B through scripts/test_queue.sh (at most 3 at a time, each
after the FROZEN check; none crashed or was resumed). This step collects them with analysis/eval_table.py and tests
E1's differences with analysis/stats.py (paired bootstrap over the 29 calls, 10,000 resamples; exact McNemar over the
5,457 core entities). Each run has its own step.

## How to reproduce

```bash
tmux new-window -d -t jobs -n queue-testB "scripts/test_queue.sh testB 3 b0:b0 agent:agent_v3 b1f:b1f b1q:b1q 2>&1 | tee -a exp/worklogs/20261125_B_queue-testB.log; exec bash"
/opt/p10/venvs/llm/bin/python -I analysis/eval_table.py testB "B0=20261125-0637_b0_testB_b0" "B1-Q=20261125-0641_b1q_testB_b1q" "B1-F=20261125-0639_b1f_testB_b1f" "Agent: ReAct v3, full harness=20261125-0638_agent_testB_agent_v3"
/opt/p10/venvs/llm/bin/python -I analysis/stats.py testB --system "B0=20261125-0637_b0_testB_b0" --system "B1-Q=20261125-0641_b1q_testB_b1q" --system "B1-F=20261125-0639_b1f_testB_b1f" --system "Agent=20261125-0638_agent_testB_agent_v3" --pair "B0>Agent" --pair "B1-Q>Agent" --pair "Agent>B1-F" --pair "B0>B1-Q" --pair "B0>B1-F"
```

## Results

Test-B, 4,417 segments, 5,457 core entities, 29 calls (frozen code freeze-v1 = f985873; the runs' [code] 87e9daa adds
only steps/ and analysis/).

| System | run_id | Core entity acc | Fixed / broken | WER | Entity WER | Segments better / worse | Harmful edit rate | Entity break rate | Tool calls / seg | Latency / seg | API $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 | `20261125-0637_b0_testB_b0` | 64.87% (3,540) | 0 / 0 | 8.85% | 31.41% | 0 / 0 | - | 0.00% | 0.00 | 0.0 s | 0.00 |
| B1-Q | `20261125-0641_b1q_testB_b1q` | 65.66% (3,583) | 243 / 200 | 9.32% | 30.60% | 710 / 1326 | 65.13% | 5.65% | 0.00 | 7.4 s | 0.00 |
| B1-F | `20261125-0639_b1f_testB_b1f` | 84.63% (4,618) | 1100 / 22 | 7.96% | 13.54% | 1290 / 112 | 7.99% | 0.62% | 0.00 | 5.6 s | 11.00 |
| Agent: ReAct v3, full harness | `20261125-0638_agent_testB_agent_v3` | 68.19% (3,721) | 240 / 59 | 8.82% | 28.28% | 731 / 691 | 48.59% | 1.67% | 4.33 | 32.3 s | 0.00 |

testB: 29 calls; paired bootstrap over calls, 10,000 resamples (seed 0); exact McNemar over core entities. Differences are B - A, in points.

| A -> B | Entity acc A / B | Δ entity acc [95% CI] | P(B better) | McNemar b / c, p | WER A / B | Δ WER [95% CI] | P(B lower WER) |
|---|---|---|---|---|---|---|---|
| B0 -> Agent | 64.87% / 68.19% | +3.32 [+2.51, +4.15] | 1.000 | 59 / 240, 4.7e-27 | 8.85% / 8.82% | -0.03 [-0.08, +0.01] | 0.914 |
| B1-Q -> Agent | 65.66% / 68.19% | +2.53 [+1.62, +3.45] | 1.000 | 157 / 295, 8.4e-11 | 9.32% / 8.82% | -0.51 [-0.60, -0.42] | 1.000 |
| Agent -> B1-F | 68.19% / 84.63% | +16.44 [+13.93, +18.92] | 1.000 | 56 / 953, 1.9e-211 | 8.82% / 7.96% | -0.85 [-0.98, -0.72] | 1.000 |
| B0 -> B1-Q | 64.87% / 65.66% | +0.79 [-0.20, +1.77] | 0.937 | 200 / 243, 0.046 | 8.85% / 9.32% | +0.47 [+0.39, +0.56] | 0.000 |
| B0 -> B1-F | 64.87% / 84.63% | +19.75 [+16.94, +22.38] | 1.000 | 22 / 1100, 3.3e-292 | 8.85% / 7.96% | -0.89 [-1.02, -0.75] | 1.000 |

- E1 on Test-B repeats Eval-10: the agent is better than B0 (+3.3 points, p < 1e-26) and than B1-Q (+2.5, p < 1e-10),
  and far below B1-F (-16.4). Its WER equals B0's (-0.03, interval includes 0); on Eval-10 it was 0.13 lower.
- B1-Q's entity gain over B0 is again borderline (+0.8, interval includes 0, McNemar p = 0.046) and it raises WER
  (+0.47); B1-F is the best system on every measure.

## Cost

Queue 06:37-09:07 (2.5 h wall): B0 30 s, B1-Q 34 min, B1-F 52 min, agent 149 min (about 2.5 GPU-hours, shared by
vLLM and the tool server). Gemini: $11.00 for B1-F on Test-B; total for the project so far $21.96 (README budget
$20-50; the user's stop line $40). Tables and tests: about 2 minutes of CPU.

## Problems and fixes

None: no crash, no resume, no retries.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125_B_queue-testB.log` | `exp/worklogs/20261125_B_queue-testB.log` | 1 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Every planned test run is done. Next (README timeline): figures in analysis/, error analysis E5 on at least 50
edits and abstentions, then the report.
