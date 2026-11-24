# theta and the B1-F thinking budget tuned on dev; B1 rerun with the fixed prompt

| Field | Value |
|---|---|
| Step | `20261124-2347_B_b1-tuning-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 23:47 UTC |
| Code | `3f7a605` |
| Runs | `20261124-2317_b1q_dev_b1q-theta0.3` (code `746173b`), `20261124-2317_b1q_dev_b1q-theta0.5` (code `746173b`), `20261124-2317_b1q_dev_b1q-theta0.7` (code `746173b`), `20261124-2317_b1q_dev_b1q-theta0.9` (code `746173b`), `20261124-2331_b1f_dev_b1f-thinkingbudget1024-lim5` (code `f082105`), `20261124-2331_b1f_dev_b1f` (code `f082105`), `20261124-2332_b1f_dev_b1f-thinkingbudget4096-lim5` (code `f082105`), `20261124-2332_b1f_dev_b1f-thinkingbudget-1-lim5` (code `f082105`), `20261124-2332_b1f_dev_b1f-thinkingbudget4096` (code `f082105`) |

## What was done

Tuned the two baseline settings that README leaves to dev, and reran the baselines with the prompts fixed by the
code review (every n-best entry that differs from h0 is shown; punctuation-only differences are not). theta, the word
confidence below which a word is marked (README: B1's marks use the agent's theta), was swept over 0.3-0.9 with B1-Q,
the cheapest system that sees the marks. B1-F's thinking budget (README: "the smallest that does not lower dev
accuracy") was compared at 0 and 4096 after 5-segment tests at 1024, 4096 and -1 (automatic). Both values went into the
configs (commit 3f7a605): theta 0.5 for every system, thinking budget 0.

## How to reproduce

```bash
for T in 0.3 0.5 0.7 0.9; do
  scripts/tmux_run.sh <ts>_b1q_dev_b1q-theta$T /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1q --split dev --config configs/b1q.yaml --set theta=$T
done
for B in 1024 4096 -1; do   # 5-segment tests of the thinking budget
  scripts/tmux_run.sh <ts>_b1f_dev_b1f-thinkingbudget$B-lim5 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1f --split dev --config configs/b1f.yaml --set gemini.thinking_budget=$B --limit 5
done
scripts/tmux_run.sh 20261124-2331_b1f_dev_b1f /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1f --split dev --config configs/b1f.yaml
scripts/tmux_run.sh 20261124-2332_b1f_dev_b1f-thinkingbudget4096 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1f --split dev --config configs/b1f.yaml --set gemini.thinking_budget=4096
```

## Results

Dev, 704 segments, 1,011 core entities (B0: 69.44%, WER 7.87%):

| System | run_id | Core entity acc | Fixed / broken | WER | Segments better / worse | Edited | Thought tokens | API cost |
|---|---|---|---|---|---|---|---|---|
| B1-Q, theta 0.3 | `20261124-2317_b1q_dev_b1q-theta0.3` | 70.72% (715) | 42 / 29 | 8.31% | 111 / 202 | 459 | 0 | $0.00 |
| B1-Q, theta 0.5 | `20261124-2317_b1q_dev_b1q-theta0.5` | 70.72% (715) | 46 / 33 | 8.37% | 111 / 213 | 467 | 0 | $0.00 |
| B1-Q, theta 0.7 | `20261124-2317_b1q_dev_b1q-theta0.7` | 69.34% (701) | 46 / 47 | 8.63% | 106 / 254 | 493 | 0 | $0.00 |
| B1-Q, theta 0.9 | `20261124-2317_b1q_dev_b1q-theta0.9` | 69.44% (702) | 47 / 47 | 8.72% | 102 / 252 | 495 | 0 | $0.00 |
| B1-F, thinking budget 0 | `20261124-2331_b1f_dev_b1f` | 89.12% (901) | 202 / 3 | 7.00% | 204 / 13 | 234 | 56,545 | $1.59 |
| B1-F, thinking budget 4096 | `20261124-2332_b1f_dev_b1f-thinkingbudget4096` | 83.28% (842) | 142 / 2 | 7.31% | 144 / 3 | 153 | 498,472 | $3.20 |

- theta = 0.5: entity accuracy is the same at 0.3 and 0.5 and lower above; a higher theta marks more words, and B1-Q
  then edits more and harms more. The agent runs of E2 and E3 already used 0.5.
- Thinking budget 0: with 4096 the model thinks about 700 tokens per segment, abstains in 551 segments instead of 470
  and fixes 142 entities instead of 202 (it harms less: 3 segments worse instead of 13). Budget 0 still thinks a little
  (thoughts in about 30% of the records, billed). In the 5-segment tests, budget 1024 gave no thoughts at all, while
  4096 and -1 gave 200-2,000 tokens per segment.
- With the fixed prompt, B1-Q at theta 0.5 gets 70.72% (70.33% before the fix) and B1-F 89.12% (89.22% before):
  these two runs are the B1 dev numbers from now on.

## Cost

theta sweep: 4 runs in parallel, 11.8 min wall on the shared vLLM (no tool server). B1-F: 6.4 min (budget 0) and
13.3 min (4096), concurrency 8; 5-segment tests under 30 s each. Gemini cost of this step: $4.89 ($1.59 + $3.20 for the
dev runs, $0.10 for the tests); Gemini total so far $6.48 (README budget $20-50).

## Problems and fixes

Two HTTP 503 answers from Gemini (one in each dev run) were retried as outages and succeeded; no record was lost.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124-2317_b1q_dev_b1q-theta0.3__run.log` | `exp/20261124-2317_b1q_dev_b1q-theta0.3/run.log` | 2 KB | - |
| `logs/20261124-2317_b1q_dev_b1q-theta0.5__run.log` | `exp/20261124-2317_b1q_dev_b1q-theta0.5/run.log` | 2 KB | - |
| `logs/20261124-2317_b1q_dev_b1q-theta0.7__run.log` | `exp/20261124-2317_b1q_dev_b1q-theta0.7/run.log` | 2 KB | - |
| `logs/20261124-2317_b1q_dev_b1q-theta0.9__run.log` | `exp/20261124-2317_b1q_dev_b1q-theta0.9/run.log` | 2 KB | - |
| `logs/20261124-2331_b1f_dev_b1f-thinkingbudget1024-lim5__run.log` | `exp/20261124-2331_b1f_dev_b1f-thinkingbudget1024-lim5/run.log` | 826 B | - |
| `logs/20261124-2331_b1f_dev_b1f__run.log` | `exp/20261124-2331_b1f_dev_b1f/run.log` | 2 KB | - |
| `logs/20261124-2332_b1f_dev_b1f-thinkingbudget4096-lim5__run.log` | `exp/20261124-2332_b1f_dev_b1f-thinkingbudget4096-lim5/run.log` | 829 B | - |
| `logs/20261124-2332_b1f_dev_b1f-thinkingbudget-1-lim5__run.log` | `exp/20261124-2332_b1f_dev_b1f-thinkingbudget-1-lim5/run.log` | 824 B | - |
| `logs/20261124-2332_b1f_dev_b1f-thinkingbudget4096__run.log` | `exp/20261124-2332_b1f_dev_b1f-thinkingbudget4096/run.log` | 2 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Both settings are final for the freeze. B1-F on Eval-10 at budget 0 should cost about $4 (2.6 times dev).
