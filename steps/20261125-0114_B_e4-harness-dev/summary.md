# E4 on dev: without the output contract, the evidence rule, the CTC check

| Field | Value |
|---|---|
| Step | `20261125-0114_B_e4-harness-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-25 01:14 UTC |
| Code | `7534979` |
| Runs | `20261125-0038_agent_dev_agent_e4_nocontract` (code `91aae62`) |

## What was done

Ran E4 on dev for the default agent (ReAct, prompt v3, full harness, budget 8). Without the output contract the
agent needs its own run (configs/agent_e4_nocontract.yaml): its final answer is the corrected transcript as free text,
aligned to h0 like the n-best differences (schema.edits_from_sentence), with no schema, no repair and no limit on the
number or length of edits; the evidence rule and the CTC check still act on every derived edit. The variants without
the evidence rule or without the CTC check need no runs: eval/rescore.py rebuilds them from the logged checks of the
default run (20261124-2356_agent_dev_agent_v3) and of the no-contract run.

## How to reproduce

```bash
scripts/tmux_run.sh 20261125-0038_agent_dev_agent_e4_nocontract /opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_e4_nocontract.yaml
/opt/p10/venvs/llm/bin/python -I eval/rescore.py exp/<run_id> --tau -15 --recheck-evidence [--no-evidence-rule] [--no-ctc-check]
/opt/p10/venvs/llm/bin/python -I eval/rescore.py exp/20261125-0038_agent_dev_agent_e4_nocontract --sweep-tau -25 0 5 --recheck-evidence
```

## Results

Dev, 704 segments, 1,011 core entities (B0: 702 correct, 69.44%, WER 7.87%), tau -15. Harmful edit rate = segments
worse / segments whose WER changed (README, Metrics).

| Harness | Source | Core entity acc | Fixed / broken | WER | Segments better / worse | Harmful edit rate |
|---|---|---|---|---|---|---|
| full (default, agent v3) | run `20261124-2356_agent_dev_agent_v3` | 73.19% (740) | 44 / 6 | 7.79% | 122 / 100 | 45% |
| without the evidence rule | v3's logged checks | 73.59% (744) | 51 / 9 | 8.00% | 124 / 156 | 56% |
| without the CTC check | v3's logged checks | 73.39% (742) | 49 / 9 | 8.07% | 115 / 153 | 57% |
| without both checks | v3's logged checks | 73.59% (744) | 64 / 22 | 9.20% | 114 / 273 | 71% |
| **without the output contract** | run `20261125-0038_agent_dev_agent_e4_nocontract` | **77.74% (786)** | 103 / 19 | **7.45%** | 243 / 163 | 40% |
| without the contract and the evidence rule | its logged checks | 78.04% (789) | 110 / 23 | 7.60% | 243 / 190 | 44% |
| without the contract and the CTC check | its logged checks | 78.14% (790) | 111 / 23 | 7.51% | 246 / 182 | 43% |
| without the contract and both checks | its logged checks | 78.24% (791) | 120 / 31 | 8.18% | 239 / 236 | 50% |

- The two checks barely change entity accuracy but keep harm down: without both, 273 segments get worse instead of 100
  and WER rises from 7.79% to 9.20%.
- The output contract costs 46 correct entities on dev. Qwen2.5-7B writes the corrected sentence well but gives word
  indices badly (step agent-prompt-dev: 17 of 43 right replacements lost to a wrong span); aligning a sentence to h0
  needs no indices. Without the contract the agent also changes more non-entity words, mostly where Whisper disagrees
  with h0 (1,437 derived edits, 273 of them one-word deletions; 116 segments with more than 3 edits), which lowers
  WER but makes 163 segments worse.
- tau for the no-contract run: 786 correct at -20 and -15, 788 at -25; -15 stays.

## Cost

No-contract run 33.6 min wall (side by side with the three E3 runs), 13.8k prompt and 0.5k completion tokens per
segment; the rescoring takes seconds. No API cost.

## Problems and fixes

None (0 retries).

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261125-0038_agent_dev_agent_e4_nocontract__run.log` | `exp/20261125-0038_agent_dev_agent_e4_nocontract/run.log` | 2 KB | - |
| `logs/20261124_B_tuning.log` | `exp/worklogs/20261124_B_tuning.log` | 14 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

README's default agent keeps the output contract; on dev the variant without it is the best agent (77.74%, above
the fixed pipeline's 75.67%). Whether the frozen default stays as planned is the user's decision. Tool budget 16
stays a stretch goal.
