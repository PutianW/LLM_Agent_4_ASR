# B1-F baseline on dev (gemini-3.8-flash for B1-F)

| Field | Value |
|---|---|
| Step | `20261124-2226_B_b1f-dev` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 22:26 UTC |
| Code | `ea78354-dirty` |
| Runs | `20261124-2214_b1f_dev_b1f` (code `a2cc870`) |

## What was done

Ran B1-F on dev: the same prompt as B1-Q, sent to gemini-3.8-flash and to no other model (an error never switches
models) through google-genai, with JSON output under the same schema, temperature 0, and a provisional thinking budget
of 0 (README: the smallest budget that does not lower dev accuracy, then frozen). The user confirmed on 11-24 that Gemini
billing is on; these are the session's first Gemini calls. A 5-segment test first ($0.022, about $0.0044 per segment)
put a full dev pass at about $3.1, under the user's $10 limit, so the full run went ahead. Every record carries its
tokens and cost (input $0.75 and output $3.75 per million tokens, thinking billed as output).

## How to reproduce

```bash
/opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1f --split dev --config configs/b1f.yaml --limit 5   # test, $0.022
scripts/tmux_run.sh 20261124-2214_b1f_dev_b1f /opt/p10/venvs/llm/bin/python -I scripts/run.py --system b1f --split dev --config configs/b1f.yaml
```

## Results

B1-F on dev, `20261124-2214_b1f_dev_b1f` (704 segments): core entity accuracy **89.22%** (902/1011; B0 69.44%), 203 entities fixed and 3 broken (McNemar p = 0); by type PERSON 84.8%, ORG 89.8%, GPE 97.5%, LOC 100.0%, PRODUCT 87.5%; WER **6.96%** (B0 7.87%), entity WER 10.03%, cased raw entity accuracy 71.12%; 243 segments edited, 205 better and 12 worse (harmful edit rate 5.5%).
Tokens: 1,557,073 input, 55,810 output and 51,006 thinking tokens (the budget of 0
still left a few hundred thinking tokens on some segments); 5.2 s per segment.

## Cost

**API cost $1.57** for the dev run plus $0.02 for the 5-segment test (README budget for B1-F: $20-50 in all).
Wall time 7.7 min (8 requests in parallel). No GPU.

## Problems and fixes

No failure (0 retries). The strong model with the word list is a high bar: 89% core entity accuracy with 3 entities
broken.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_B_b1f-dev.log` | `exp/worklogs/20261124_B_b1f-dev.log` | 746 B | - |
| `logs/20261124-2214_b1f_dev_b1f__run.log` | `exp/20261124-2214_b1f_dev_b1f/run.log` | 1 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Thinking budget: README asks for the smallest that does not lower dev accuracy; 0 is the smallest, so it stays
unless a larger budget is tried and found better. Eval-10 after the freeze: about $5 at this rate.
