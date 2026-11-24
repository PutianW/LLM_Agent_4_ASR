# Agent v1 (prompt v1) on dev, with the review fixes; tau sweep

| Field | Value |
|---|---|
| Step | `20261124-2257_B_agent-v1-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 22:57 UTC |
| Code | `9142aec` |
| Runs | `20261124-2236_agent_dev_agent_v1` (code `dfe3e90`) |

## What was done

An analysis of agent v0's dev outputs showed recall as the bottleneck: of B0's 309 wrong core entities, 221 have
every word in the call's word list, but v0 never touched 187 of them (124 of these fixable from the list), mostly names
that OWSM was sure of and so left unmarked; and 20 of its 30 right proposals failed the evidence rule because it never
looked the word up. Prompt v1 (agent/prompts.py system_prompt(), built from the tool set so that E3 can use it) says that
misrecognized names are often unmarked, makes every name a candidate, asks for a lookup before an edit, tells the agent
to listen without hints first, and how to read verify's delta. Then the code review's fixes came in (verify now scores
a replacement in h0's case and punctuation, so a correct fix written in lower case or without h0's comma is no longer
penalized by several points; see the step `review-fixes-wed`), and agent v1 ran on dev with them
(configs/agent_v1.yaml: theta 0.5 and tau -10, both provisional). A first v1 run and a first E2 (a) run were stopped
when the fixes came in (partial outputs kept in exp/20261124-2231_agent_dev_agent_v1 and
exp/20261124-2229_agent_dev_agent_fixed). Finally tau was swept over v1's logged edits with the current evidence rule
(eval/rescore.py --recheck-evidence), with no new run.

## How to reproduce

```bash
scripts/tmux_run.sh 20261124-2236_agent_dev_agent_v1 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_v1.yaml
/opt/p10/venvs/llm/bin/python -I eval/rescore.py exp/20261124-2236_agent_dev_agent_v1 --sweep-tau -30 0 2.5 --recheck-evidence
```

## Results

Agent v1 on dev, `20261124-2236_agent_dev_agent_v1` (704 segments, as run at tau -10): core entity accuracy **71.61%** (724/1011;
v0 70.13%, B0 69.44%), 26 entities fixed and 4 broken (McNemar p = 5.9e-05); WER **7.74%** (B0 7.87%);
entity WER 24.88%; 200 segments edited, 88 better and 56 worse. Behaviour: 2,853 tool calls
(lookup_terms 1,364, verify 1,152, listen_span 323, search_docs 8, listen_full 5, a non-existent tool 1); 842 edits
proposed, 241 kept (477 failed the evidence rule, 431 the CTC check); 10.1k prompt and 410 completion tokens and 25 s
per segment.

tau sweep with the current evidence rule (eval/rescore.py, no new run): entity accuracy is flat, 726/1011 (71.81%) for
tau from -27.5 to -15 and 724 at -10; WER rises as tau falls (7.74% at -10, 7.79% at -15, 7.89% at -22.5); segments made
worse 45 at -10 and 59 at -15. The most conservative tau on the plateau is -15.

## Cost

Wall time 19.2 min (16 segments in parallel; vLLM and the tool server shared with the E2 (a) run).
No API cost.

## Problems and fixes

No failure (0 retries). The agent still rarely listens to the whole segment (listen_full 5 times in 704 segments) and
once called a tool that does not exist (answered as an error).

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124-2236_agent_dev_agent_v1__run.log` | `exp/20261124-2236_agent_dev_agent_v1/run.log` | 2 KB | - |
| `logs/20261124_B_tuning.log` | `exp/worklogs/20261124_B_tuning.log` | 4 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Choose tau with E2 (a)'s logs too (one tau for the harness), then E3's tool groups at that tau. theta is still 0.5.
