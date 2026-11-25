# ReAct prompt tuned on dev (v2, v3); fixed pipeline rerun; E4 without the contract built

| Field | Value |
|---|---|
| Step | `20261125-0039_B_agent-prompt-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 00:39 UTC |
| Code | `91aae62` |
| Runs | `20261124-2328_agent_dev_agent_v2` (code `155bda2`), `20261124-2356_agent_dev_agent_v3` (code `bb1f013`), `20261124-2357_agent_dev_agent_fixed` (code `bb1f013`), `20261124-2356_agent_dev_agent_e4_nocontract-lim5` (code `bb1f013`) |

## What was done

Tuned the ReAct agent's prompt on dev, because E2 had the fixed pipeline (a) 4 points ahead of ReAct v1. The miss
analysis showed two causes: v1 hardly listened (listen_full in 5 of 704 segments), and it lost correct names to edits
whose span was one word too wide (it copied 2-word lookup spans into 1-word edits, which delete a neighbour and fail the
evidence rule's position check). Prompt v2 (155bda2) says how spans work, says that an edit replaces exactly its span,
and starts with listen_full; the tools now echo the span's h0 words (span_words; verify adds replaces and a note when an
edit deletes words). Prompt v3 (bb1f013) gives every span to the agent as first and last word (inclusive; converted to
[w_start, w_end) before the tool server, the harness and the logs) and looks up the most doubtful candidates first. The
fixed pipeline was rerun on the current code, a harness change (narrowing unsupported shortening edits) was simulated
and dropped, and E4's run without the output contract was built (d3170a6) and tested on 5 segments.

## How to reproduce

```bash
scripts/tmux_run.sh 20261124-2328_agent_dev_agent_v2 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_v2.yaml
scripts/tmux_run.sh 20261124-2356_agent_dev_agent_v3 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_v3.yaml
scripts/tmux_run.sh 20261124-2357_agent_dev_agent_fixed /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_fixed.yaml
scripts/tmux_run.sh 20261124-2356_agent_dev_agent_e4_nocontract-lim5 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_e4_nocontract.yaml --limit 5
/opt/p10/venvs/llm/bin/python -I eval/rescore.py exp/<run_id> --sweep-tau -25 -5 5 --recheck-evidence
/opt/p10/venvs/llm/bin/python -I eval/rescore.py exp/<run_id> --tau -15 --recheck-evidence [--no-evidence-rule] [--no-ctc-check]
# tool server restarted in tmux services:tool on 155bda2 (23:28) and bb1f013 (23:55), with no run in flight
```

## Results

Dev, 704 segments, 1,011 core entities (B0: 702 correct, 69.44%, WER 7.87%); tau -15, current evidence rule:

| Agent | run_id | Core entity acc | Fixed / broken | WER | Segments better / worse | listen_full in segments |
|---|---|---|---|---|---|---|
| ReAct v1 | `20261124-2236_agent_dev_agent_v1` | 71.81% (726) | 28 / 4 | 7.79% | 81 / 59 | 5 |
| ReAct v2 | `20261124-2328_agent_dev_agent_v2` | 72.80% (736) | 43 / 9 | 7.78% | 126 / 98 | 491 |
| ReAct v3 | `20261124-2356_agent_dev_agent_v3` | **73.19% (740)** | 44 / 6 | 7.79% | 122 / 100 | 519 |
| Fixed pipeline (a), rerun on bb1f013 | `20261124-2357_agent_dev_agent_fixed` | **75.67% (765)** | 68 / 5 | 7.68% | 148 / 102 | 704 |

- v3 is the final ReAct prompt (agent_v3.yaml; E3 and E4 configs moved to it in 91aae62). The fixed pipeline is still
  25 entities ahead; its rerun matches the first run (766 at tau -15).
- Right replacements lost to a wrong span (of the core entities h0 gets wrong): v1 22 of 42, v2 18 of 41, v3 17 of 43,
  (a) 8 of 60. Inclusive spans did not help: Qwen still gives a 2-word span for a 1-word name in most of them.
- tau stays -15: v3 peaks at -25 (745), (a) at -20 to -15 (765).
- Simulated harness change, not adopted: narrowing an edit whose shortening has no positional evidence to the h0 words
  its replacement lines up with (re-verified with the tool server) gives v3 751 (+11) and (a) 770 (+5), but 21 and 3
  more segments worse; it would change README's evidence rule and does not close the gap.
- E4 from the logs at tau -15 (v3 / (a)): without the evidence rule 744 / 768 correct, 156 / 118 segments worse;
  without the CTC check 742 / 764, 153 / 135 worse; without both 744 / 769, 273 / 161 worse (full harness: 740 / 765,
  100 / 102 worse).

## Cost

v2 20.2 min wall alone; v3 38.7 min and (a) 36.8 min run side by side; the 5-segment test 1 min. Tool-server GPU time:
v2 21 min, v3 22 min, (a) 18 min (mostly Whisper); vLLM shared. Tokens per segment: v3 14.1k prompt / 0.5k completion,
(a) 1.5k / 0.1k. No API cost.

## Problems and fixes

v3's inclusive interface did not fix the span errors it targets. Two v3 tool calls had w_first -1; the tool server
answered with an error (an outcome). No retries in any run.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124-2328_agent_dev_agent_v2__run.log` | `exp/20261124-2328_agent_dev_agent_v2/run.log` | 2 KB | - |
| `logs/20261124-2356_agent_dev_agent_v3__run.log` | `exp/20261124-2356_agent_dev_agent_v3/run.log` | 2 KB | - |
| `logs/20261124-2357_agent_dev_agent_fixed__run.log` | `exp/20261124-2357_agent_dev_agent_fixed/run.log` | 2 KB | - |
| `logs/20261124-2356_agent_dev_agent_e4_nocontract-lim5__run.log` | `exp/20261124-2356_agent_dev_agent_e4_nocontract-lim5/run.log` | 846 B | - |
| `logs/20261124_B_tuning.log` | `exp/worklogs/20261124_B_tuning.log` | 12 KB | - |
| `logs/tool.log` | `/opt/p10/exp/services/tool.log` | 243 KB | cut from 36,724 lines (4.5 MB) to the first 200 and last 2,000 |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

The user decides whether the default agent stays ReAct (README's plan) or becomes the fixed pipeline. E3 (v3) and E4
without the contract are running on dev (20261125-0038_*). The freeze waits for the user.
