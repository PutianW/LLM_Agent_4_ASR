# E3 on dev: tool groups (none, ASR, knowledge, both)

| Field | Value |
|---|---|
| Step | `20261124-2333_A_e3-tools-dev` |
| Track | A |
| Status | done |
| Saved | 2026-11-24 23:33 UTC |
| Code | `f082105` |
| Runs | `20261124-2257_agent_dev_agent_e3_none` (code `9142aec`), `20261124-2301_agent_dev_agent_e3_asr` (code `ce8fd21`), `20261124-2257_agent_dev_agent_e3_kb` (code `9142aec`) |

## What was done

Ran E3's tool groups on dev (README, Experiments): agent v1 (ReAct, prompt v1 built from its tool set, the full
harness, budget 8) with no tools, with the ASR tools only (listen_full, listen_span, verify) and with the knowledge tools
only (lookup_terms, search_docs); "both" is agent v1 itself (step agent-v1-dev). The harness is the same in all of them,
so the CTC check calls verify through the tool server even when the agent has no tools. All are scored at the tuned tau
-15 with the current evidence rule (eval/rescore.py over each run's logged edits).

## How to reproduce

```bash
for C in agent_e3_none agent_e3_kb agent_e3_asr; do
  scripts/tmux_run.sh <ts>_agent_dev_$C /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/$C.yaml
done
/opt/p10/venvs/llm/bin/python -I eval/rescore.py exp/<run_id> --tau -15 --recheck-evidence
```

## Results

Dev, 704 segments, 1,011 core entities (B0: 69.44%, WER 7.87%), all at tau -15 with the current evidence rule:

| Tools | run_id | Core entity acc | Fixed / broken | WER | Segments better / worse | Tool calls / seg | Latency / seg |
|---|---|---|---|---|---|---|---|
| no tools | `20261124-2257_agent_dev_agent_e3_none` | 0.6884 (696/1011) | 16 / 22 | 0.0804 | 91 / 134 | 0.00 | 4.3 s |
| ASR tools only | `20261124-2301_agent_dev_agent_e3_asr` | 0.7102 (718/1011) | 21 / 5 | 0.0784 | 67 / 57 | 2.80 | 35.2 s |
| knowledge tools only | `20261124-2257_agent_dev_agent_e3_kb` | 0.7191 (727/1011) | 26 / 1 | 0.0792 | 60 / 74 | 3.09 | 21.7 s |
| both (agent v1) | `20261124-2236_agent_dev_agent_v1` | 0.7181 (726/1011) | 28 / 4 | 0.0779 | 81 / 59 | 4.05 | 25.0 s |

Each tool group helps (over B0's 702 correct entities: no tools -6, ASR tools +16, knowledge tools +25, both +24). With
both groups, ReAct v1 does no better than with the knowledge tools alone: it rarely listens when it can look terms up
(listen_full in 5 of 704 segments, against 222 with the ASR tools only), and it loses correct names to edits whose span
is one word too wide (prompt v2 targets both; its dev run is a later step). Without tools the agent copies n-best alternatives,
which pass the evidence rule (they differ from h0) and the CTC check (they are acoustically close to h0), and it does
more harm than good: 134 segments worse, against 57-74 with tools.

## Cost

None about 3 min, knowledge only 16 min, ASR only about 25 min (sharing vLLM and the tool server with other runs);
no API cost.

## Problems and fixes

No failure. The none and knowledge-only runs used the agent code 9142aec and the ASR-only run ce8fd21 (the code of
97c5e41: prompts that skip punctuation-only alternatives, in about 38 segments); all used the tool server dfe3e90 (verify without the case
variants of 97c5e41). Differences this small are acceptable for a dev comparison; the frozen code reruns all of E3 on
Eval-10.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124-2257_agent_dev_agent_e3_none__run.log` | `exp/20261124-2257_agent_dev_agent_e3_none/run.log` | 2 KB | - |
| `logs/20261124-2301_agent_dev_agent_e3_asr__run.log` | `exp/20261124-2301_agent_dev_agent_e3_asr/run.log` | 2 KB | - |
| `logs/20261124-2257_agent_dev_agent_e3_kb__run.log` | `exp/20261124-2257_agent_dev_agent_e3_kb/run.log` | 2 KB | - |
| `logs/20261124_B_tuning.log` | `exp/worklogs/20261124_B_tuning.log` | 9 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Leaving out one tool at a time stays a stretch goal. E3 on Eval-10 after the freeze.
