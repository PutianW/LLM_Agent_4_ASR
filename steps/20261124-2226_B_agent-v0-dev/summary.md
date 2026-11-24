# Agent v0 with real tools on dev; evidence-rule fixes

| Field | Value |
|---|---|
| Step | `20261124-2226_B_agent-v0-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 22:26 UTC |
| Code | `bd29fad` |
| Runs | `20261124-2214_agent_dev_agent_v0` (code `a2cc870`) |

## What was done

Fixed the two evidence-rule gaps found on 11-24, with one unit test each (agent/test_agent.py, 14 tests): an edit
that brings in no new word (it shortens, deletes or reorders) now needs a 5-best alternative or a listen transcript that
has exactly the replacement at that position (aligned to h0's content words, so punctuation cannot misplace a span),
and an n-best alternative counts as evidence only where it differs from h0. README's Harness section states the rule
(approved by the user). Then ran agent v0 (configs/agent_v0.yaml: ReAct, the five core tools through the tool server,
the full harness, budget 8, provisional theta 0.5 and tau -10) on dev. On 5-segment tests the agent first copied n-best
alternatives and barely used the tools, and both the agent and B1 returned edits that change nothing, so v0's prompt got
a short working procedure (look up a suspicious name, check the candidate by listening or verify) and the contract now
drops no-op edits.

## How to reproduce

```bash
/opt/p10/venvs/llm/bin/python -I agent/test_agent.py
/opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_v0.yaml --limit 5   # tests
scripts/tmux_run.sh 20261124-2214_agent_dev_agent_v0 /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_v0.yaml
```

## Results

Agent v0 on dev, `20261124-2214_agent_dev_agent_v0` (704 segments): core entity accuracy **70.13%** (709/1011; B0 69.44%),
**11 entities fixed and 4 broken** (McNemar p = 0.118), WER **7.81%** (B0 7.87%), entity WER
26.44%; 179 segments edited, 67 better and 53 worse (harmful edit rate 44.2%).
Behaviour: 2019 tool calls (lookup_terms 1,019, verify 849, listen_span 147, search_docs 3, listen_full 0,
and 1 call to a tool that does not exist), mostly 3 LLM steps per segment; 714 edits proposed, 204 kept (399 failed the
evidence rule, 341 the CTC check at tau -10); 38 segments with a contract problem (repaired or abstained); 7.5k prompt
and 330 completion tokens and 14.3 s per segment.

## Cost

Wall time 10.7 min (16 segments in parallel, sharing vLLM with the B1-Q run for its first 4 minutes).
Tool-server GPU time 156 s (verify 105 s, listen_span 51 s); vLLM ran on the shared GPU. No API cost.

## Problems and fixes

No failure or outage (0 retries). Quality problems for the tuning day: the agent never calls listen_full and rarely
search_docs; it proposes many edits the harness rejects; it still edits common words now and then (a word list holds
common words too, so lookup_terms "supports" them). tau = -10 is provisional: verify scored a correct name fix at -7 on
dev, because OWSM prefers its own output.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_B_agent-v0.log` | `exp/worklogs/20261124_B_agent-v0.log` | 3 KB | - |
| `logs/20261124-2214_agent_dev_agent_v0__run.log` | `exp/20261124-2214_agent_dev_agent_v0/run.log` | 2 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

11-26: tune tau from this run's logged edits (eval/rescore.py, no new runs), theta and the prompt on dev; E2 (a)
(configs/agent_fixed.yaml, agent/flow_fixed.py, written and not yet run) against this run; E3's tool groups; E4's
variants from the logged edits.
