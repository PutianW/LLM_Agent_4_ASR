# Code review of the tool server, harness, baselines and runner; fixes

| Field | Value |
|---|---|
| Step | `20261124-2300_B_review-fixes-wed` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 23:00 UTC |
| Code | `97c5e41` |
| Runs | `20261124-2229_agent_dev_agent_fixed` (code `8d8667f`), `20261124-2231_agent_dev_agent_v1` (code `61393b0`) |

## What was done

An adversarial review workflow (three lenses: tool server, agent harness and loop, baselines and runner; each finding
re-checked by a refuting agent; 23 findings) audited the code of 11-24/25 while the first dev runs went. The confirmed
ones were fixed in three commits (dfe3e90, 9142aec, 97c5e41), the tool server was restarted on the first, and the agent
runs that were in flight then were stopped and run again (their partial outputs are kept). Most other verdicts were "real in the reviewed
code, already fixed at HEAD".

## How to reproduce

```bash
/opt/p10/venvs/llm/bin/python -I agent/test_agent.py       # 22 tests
/opt/p10/venvs/audio/bin/python -I eval/test_metrics.py    # 25 tests
# tool server restarted in tmux services:tool on dfe3e90 (asr/server.py)
```

## Results

Fixed (all with tests where they are logic):
- verify scored case and punctuation: a correct fix written in lower case, or without h0's trailing comma or the
  window-final period, lost several points of delta from that alone. agent.schema.fit puts a replacement in h0's form
  (capital of the replaced word, trailing sentence punctuation) in the contract and in verify; on a dev segment the
  right CFO-name fix went from delta -10.3 to -5.4. The last verdict showed that fit alone never lower-cases and can
  capitalize wrongly, so verify now keeps the best delta over the replacement's case variants (as written, as fit
  writes it, in the replaced words' case pattern); the harness still applies the agent's text. Per-word confidences
  follow the front end's definition.
- Tool server: an internal failure was HTTP 200 ok:false (an outcome, cached by the agent); now HTTP 500, which clients
  retry as an outage. Hints capped at 300 characters; listen_span's covers always holds the requested span; a cached
  answer reports the original computation's cost, so a run's cost does not depend on earlier runs.
- B1-F: no request timeout (a stalled call would hang the run) and httpx2/httpx transport errors were not retried;
  now a 120 s timeout and transport errors are outages.
- Runner: after a crash or Ctrl-C the queued segments kept being sent; now cancelled. results/config.yaml took the
  commit at the end of the run; now the one at the start. Retries are in the [metrics] line.
- Harness: a bare-string hint was split into characters (and then not excluded); n-best words that h0 has anywhere
  are no evidence (README's wording); a near copy of a hint (shared stem of 4+ letters) is excluded like the hint;
  after a failed repair the agent abstains (README); a final answer that is JSON but not an object no longer crashes.
- Prompts: they dropped nbest[0], which differs from greedy h0 in 145 of 704 dev records; every differing entry is
  now shown. Punctuation-only tokens are no longer differences (40 such "alternatives" were shown in 38 dev segments,
  and 20 words were marked * only because of them).
- eval/rescore.py --recheck-evidence applies the current evidence rule to an earlier run's logged tool results.
Not changed (verdict: not a defect): thinking_budget 0 still lets gemini-3.8-flash think a little (207 of 704 records;
the thoughts are recorded and billed). Known limitation: the position check reads the one alignment lev_align returns,
so equivalent edits can get different verdicts in an alignment tie.

## Cost

About 50 minutes; the review agents used the tool server and vLLM for at most 30 requests and never the Gemini API.
The two stopped runs used about 10 minutes of the shared GPU. No API cost.

## Problems and fixes

The B0, B1-Q, B1-F and agent v0 dev runs of 11-24 (steps b1q-dev, b1f-dev, agent-v0-dev) used the code before these
fixes: their prompts lacked nbest[0] where it differed from h0, and B1-F could have hung on a stalled connection (it
did not). Their numbers stand as recorded; the tuning runs use the fixed code. A first patch script failed on a quoting
error and changed nothing; it was rewritten.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_B_review-fixes.log` | `exp/worklogs/20261124_B_review-fixes.log` | 177 B | - |
| `logs/20261124-2229_agent_dev_agent_fixed__run.log` | `exp/20261124-2229_agent_dev_agent_fixed/run.log` | 567 B | - |
| `logs/20261124-2231_agent_dev_agent_v1__run.log` | `exp/20261124-2231_agent_dev_agent_v1/run.log` | 510 B | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Rerun B1-Q and B1-F with the fixed prompt (and the tuned theta) before the freeze, so that E1's baselines and the
agent see the same prompt.
