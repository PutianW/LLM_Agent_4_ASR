# Eval-10 significance tests for E1-E4

| Field | Value |
|---|---|
| Step | `20261125-0743_B_eval10-stats` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 07:43 UTC |
| Code | `5f3dbaa` |
| Runs | none |

## What was done

Tested the Eval-10 differences of E1-E4 for significance as README's Metrics section asks: a paired bootstrap over
the 11 calls (10,000 resamples, seed 0) for the difference in core entity accuracy and in WER, and the exact McNemar
test over the 2,351 core entities. The systems are the Eval-10 runs of steps b0-eval10 ... e3-kb-eval10, and the
variants rebuilt from logged checks (E2 (a) with the full harness; E4 without the evidence rule, without the CTC
check, without both), with analysis/stats.py (commit 5f3dbaa; analysis/ is outside the frozen tree).

## How to reproduce

```bash
/opt/p10/venvs/llm/bin/python -I analysis/stats.py eval10 --system "B0=20261125-0340_b0_eval10_b0" --system "B1-Q=20261125-0343_b1q_eval10_b1q" --system "B1-F=20261125-0342_b1f_eval10_b1f" --system "Agent=20261125-0341_agent_eval10_agent_v3" --system "E2 (a) CTC only=20261125-0357_agent_eval10_agent_fixed" --system "E2 (a) full harness=20261125-0357_agent_eval10_agent_fixed:full" --system "E3 none=20261125-0546_agent_eval10_agent_e3_none" --system "E3 ASR=20261125-0543_agent_eval10_agent_e3_asr" --system "E3 knowledge=20261125-0545_agent_eval10_agent_e3_kb" --system "E4 no evidence rule=20261125-0341_agent_eval10_agent_v3:noev" --system "E4 no CTC check=20261125-0341_agent_eval10_agent_v3:noctc" --system "E4 no checks=20261125-0341_agent_eval10_agent_v3:none" --system "E4 no contract=20261125-0401_agent_eval10_agent_e4_nocontract" --pair "B0>Agent" ... --pair "Agent>E4 no contract"   # pairs as in the table
```

## Results

eval10: 11 calls; paired bootstrap over calls, 10,000 resamples (seed 0); exact McNemar over core entities. Differences are B - A, in points.

| A -> B | Entity acc A / B | Δ entity acc [95% CI] | P(B better) | McNemar b / c, p | WER A / B | Δ WER [95% CI] | P(B lower WER) |
|---|---|---|---|---|---|---|---|
| B0 -> Agent | 66.99% / 71.20% | +4.21 [+2.74, +5.84] | 1.000 | 25 / 124, 5.7e-17 | 9.40% / 9.27% | -0.13 [-0.25, -0.05] | 1.000 |
| B1-Q -> Agent | 68.23% / 71.20% | +2.98 [+1.70, +4.46] | 1.000 | 65 / 135, 8.3e-07 | 9.75% / 9.27% | -0.49 [-0.59, -0.38] | 1.000 |
| Agent -> B1-F | 71.20% / 87.32% | +16.12 [+12.94, +20.49] | 1.000 | 26 / 405, 1.4e-88 | 9.27% / 8.36% | -0.90 [-1.09, -0.76] | 1.000 |
| B0 -> B1-Q | 66.99% / 68.23% | +1.23 [-0.04, +2.58] | 0.970 | 78 / 107, 0.039 | 9.40% / 9.75% | +0.35 [+0.20, +0.50] | 0.000 |
| B0 -> B1-F | 66.99% / 87.32% | +20.33 [+16.58, +25.28] | 1.000 | 11 / 489, 6.8e-129 | 9.40% / 8.36% | -1.04 [-1.32, -0.85] | 1.000 |
| Agent -> E2 (a) CTC only | 71.20% / 73.97% | +2.76 [+1.60, +4.22] | 1.000 | 55 / 120, 1e-06 | 9.27% / 9.15% | -0.12 [-0.19, -0.05] | 1.000 |
| Agent -> E2 (a) full harness | 71.20% / 73.71% | +2.51 [+1.48, +3.74] | 1.000 | 53 / 112, 5.1e-06 | 9.27% / 9.11% | -0.16 [-0.22, -0.10] | 1.000 |
| Agent -> E3 none | 71.20% / 65.76% | -5.44 [-6.97, -3.96] | 0.000 | 154 / 26, 2.5e-23 | 9.27% / 9.62% | +0.36 [+0.26, +0.44] | 0.000 |
| Agent -> E3 ASR | 71.20% / 70.06% | -1.15 [-1.84, -0.26] | 0.007 | 83 / 56, 0.027 | 9.27% / 9.29% | +0.02 [-0.07, +0.12] | 0.348 |
| Agent -> E3 knowledge | 71.20% / 71.59% | +0.38 [-0.57, +1.35] | 0.776 | 72 / 81, 0.52 | 9.27% / 9.41% | +0.14 [+0.06, +0.23] | 0.001 |
| E3 ASR -> E3 knowledge | 70.06% / 71.59% | +1.53 [+0.39, +2.70] | 0.995 | 68 / 104, 0.0074 | 9.29% / 9.41% | +0.13 [+0.07, +0.18] | 0.000 |
| B0 -> E3 none | 66.99% / 65.76% | -1.23 [-1.96, -0.43] | 0.001 | 79 / 50, 0.013 | 9.40% / 9.62% | +0.22 [+0.13, +0.29] | 0.000 |
| Agent -> E4 no evidence rule | 71.20% / 71.50% | +0.30 [-0.12, +0.81] | 0.888 | 14 / 21, 0.31 | 9.27% / 9.46% | +0.19 [+0.15, +0.23] | 0.000 |
| Agent -> E4 no CTC check | 71.20% / 71.16% | -0.04 [-0.24, +0.20] | 0.269 | 8 / 7, 1 | 9.27% / 9.60% | +0.34 [+0.28, +0.39] | 0.000 |
| Agent -> E4 no checks | 71.20% / 70.27% | -0.94 [-1.53, -0.39] | 0.000 | 61 / 39, 0.035 | 9.27% / 10.69% | +1.42 [+1.32, +1.53] | 0.000 |
| Agent -> E4 no contract | 71.20% / 75.58% | +4.38 [+2.97, +5.94] | 1.000 | 39 / 142, 5.9e-15 | 9.27% / 8.96% | -0.31 [-0.48, -0.17] | 1.000 |

- E1: the agent is better than B0 (+4.2 points, McNemar p < 1e-16; WER -0.13 points, interval below 0) and than
  B1-Q (+3.0, p < 1e-6; WER -0.49), and worse than B1-F (-16.1, p < 1e-87). B1-Q's gain over B0 is borderline
  (+1.2, interval [-0.04, +2.58], p = 0.039) and it raises WER (+0.35).
- E2: the fixed pipeline beats ReAct with either harness reading (+2.8 / +2.5 points, p < 1e-5; WER lower too).
- E3: without tools the agent is below the agent (-5.4) and below B0 (-1.2, p = 0.013); the ASR tools alone are
  below both groups (-1.2, p = 0.027); the knowledge tools alone are not different from both groups (+0.4, p = 0.52)
  and better than the ASR tools alone (+1.5, p = 0.007).
- E4: removing the evidence rule or the CTC check does not change entity accuracy significantly (p = 0.31 and 1) but
  raises WER (+0.19 and +0.34, intervals above 0); removing both lowers accuracy (-0.9, p = 0.035) and raises WER by
  1.4 points. Removing the output contract raises accuracy by 4.4 points (p < 1e-14) and lowers WER (-0.31).
- With 11 calls the bootstrap intervals are wide; McNemar uses every entity.

## Cost

About 1 minute of CPU (13 systems scored once each; 16 pairs). No GPU, no API cost.

## Problems and fixes

None.

## Logs

No logs for this step.

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Test-B: the same tests for E1 once the agent's Test-B run ends. Then figures and E5 (error analysis).
