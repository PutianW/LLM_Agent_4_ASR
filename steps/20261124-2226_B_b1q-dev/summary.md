# B1-Q baseline on dev (gemini-3.8-flash for B1-F)

| Field | Value |
|---|---|
| Step | `20261124-2226_B_b1q-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 22:26 UTC |
| Code | `ea78354` |
| Runs | `20261124-2214_b1q_dev_b1q` (code `a2cc870`) |

## What was done

Wrote baselines/b1.py and the run.py systems b1q and b1f (README, Baselines), and ran B1-Q on dev: Qwen2.5-7B-Instruct
through the shared vLLM gets one prompt per segment, with h0 as numbered words with confidence marks (provisional theta 0.5),
the 5-best list as differences from h0 (the agent's segment prompt) and the call's ConEC word list (words only,
comma-separated); no audio, no tools. The answer is the agent's JSON contract with an optional short reasoning first (a
one-shot model can then reason before it answers), produced with vLLM structured output; the valid edits are kept without
the evidence rule or the CTC check.

## How to reproduce

```bash
/opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1q --split dev --config configs/b1q.yaml --limit 5   # test
scripts/tmux_run.sh 20261124-2214_b1q_dev_b1q /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1q --split dev --config configs/b1q.yaml
```

## Results

B1-Q on dev, `20261124-2214_b1q_dev_b1q` (704 segments): core entity accuracy **70.33%** (711/1011; B0 69.44%), 44 entities fixed and 35 broken (McNemar p = 0.368); by type PERSON 58.4%, ORG 70.5%, GPE 94.2%, LOC 93.5%, PRODUCT 71.2%; WER **8.38%** (B0 7.87%), entity WER 26.05%, cased raw entity accuracy 52.52%; 479 segments edited, 116 better and 214 worse (harmful edit rate 64.8%).
Behaviour: 2244 prompt and 72 completion tokens per segment, 5.7 s per segment.

## Cost

Wall time 4.2 min (16 segments in parallel, sharing vLLM with the agent v0 run). No API cost.

## Problems and fixes

No failure (0 retries). Qwen alone edits far too often: 479 of 704 segments, 214 of them made worse, so WER rises
although entity accuracy gains 0.9 points; the prompt and theta are tuned on dev on 11-26. The 5-segment test was logged
in the worklog of the agent v0 step (`20261124_B_agent-v0.log`).

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124-2214_b1q_dev_b1q__run.log` | `exp/20261124-2214_b1q_dev_b1q/run.log` | 1 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Tune theta and the prompt on dev (11-26). The same prompt goes to B1-F.
