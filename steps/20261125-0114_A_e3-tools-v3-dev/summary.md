# E3 on dev with prompt v3: tool groups

| Field | Value |
|---|---|
| Step | `20261125-0114_A_e3-tools-v3-dev` |
| Track | A |
| Status | done |
| Saved | 2026-11-25 01:14 UTC |
| Code | `cb98548` |
| Runs | `20261125-0038_agent_dev_agent_e3_none` (code `91aae62`), `20261125-0038_agent_dev_agent_e3_asr` (code `91aae62`), `20261125-0038_agent_dev_agent_e3_kb` (code `91aae62`) |

## What was done

Reran E3's tool groups on dev with prompt v3, the final ReAct prompt (step agent-prompt-dev), so that the E3
configurations that would be frozen (configs/agent_e3_{none,asr,kb}.yaml, prompt v3, theta 0.5, tau -15) have run end to
end and have dev numbers. "Both" is agent v3 itself. The runs score with the configs' own settings (tau -15; the
evidence rule of the current code), so the table is their own [metrics] line.

## How to reproduce

```bash
for C in agent_e3_none agent_e3_kb agent_e3_asr; do
  scripts/tmux_run.sh 20261125-0038_agent_dev_$C /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/$C.yaml
done
```

## Results

Dev, 704 segments, 1,011 core entities (B0: 702 correct, 69.44%, WER 7.87%), tau -15:

| Tools | run_id | Core entity acc | Fixed / broken | WER | Segments better / worse | Tool calls / seg |
|---|---|---|---|---|---|---|
| no tools | `20261125-0038_agent_dev_agent_e3_none` | 67.95% (687) | 19 / 34 | 8.09% | 96 / 146 | 0.00 |
| ASR tools only | `20261125-0038_agent_dev_agent_e3_asr` | 72.11% (729) | 39 / 12 | 7.80% | 99 / 90 | 4.42 |
| knowledge tools only | `20261125-0038_agent_dev_agent_e3_kb` | 74.28% (751) | 56 / 7 | 7.88% | 94 / 95 | 4.05 |
| both (agent v3, the default) | `20261124-2356_agent_dev_agent_v3` | 73.19% (740) | 44 / 6 | 7.79% | 122 / 100 | 4.44 |

Over B0: no tools -15, ASR tools +27, knowledge tools +49, both +38. As with prompt v1 (step e3-tools-dev), the knowledge
tools carry the gain and adding the ASR tools to them does not help the ReAct agent on dev; without tools the agent does
more harm than good (34 entities broken, 146 segments worse).

## Cost

Run side by side with the E4 run: none 6.4 min, knowledge 31.2 min, ASR 32.8 min wall; vLLM and the tool server
shared. No API cost.

## Problems and fixes

None (0 retries).

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0038_agent_dev_agent_e3_none__run.log` | `exp/20261125-0038_agent_dev_agent_e3_none/run.log` | 2 KB | - |
| `logs/20261125-0038_agent_dev_agent_e3_asr__run.log` | `exp/20261125-0038_agent_dev_agent_e3_asr/run.log` | 2 KB | - |
| `logs/20261125-0038_agent_dev_agent_e3_kb__run.log` | `exp/20261125-0038_agent_dev_agent_e3_kb/run.log` | 2 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

E3 on Eval-10 after the freeze, with these configs. Leaving out one tool at a time stays a stretch goal.
