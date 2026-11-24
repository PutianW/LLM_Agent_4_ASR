# Agent v0 skeleton: ReAct loop, edit contract and harness, with fake tools

| Field | Value |
|---|---|
| Step | `20261124-2122_B_agent-skeleton` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 21:22 UTC |
| Code | `cd921ba` |
| Runs | none |

## What was done

Wrote the agent skeleton (B-track stretch item of 11-24; agent v0 is a core item of 11-25) with tools that return
fake values, as asked. `agent/schema.py`: the edit contract (spans over h0 words, at most 3 edits of at most 4 words,
no overlaps, abstention) and the JSON schema of the final answer. `agent/prompts.py`: h0 as numbered words with *
marks (confidence below theta or n-best disagreement) and the n-best as differences from h0. `agent/tools.py`: the
tool definitions for vLLM tool calling, `ToolClient` for the tool server contract with CLAUDE.md's outage rule
(retry up to 10 minutes, then stop without writing the segment), and `FakeTools`. `agent/harness.py`: evidence rule
and CTC check, both computed for every proposed edit. `agent/react.py`: the ReAct loop (budget 8, per-segment cache
of repeated calls, structured final answer with one repair attempt). `scripts/run.py --system agent` runs it with 16
segments in parallel. 11 unit tests in `agent/test_agent.py`.

## How to reproduce

```bash
VIRTUAL_ENV=/opt/p10/venvs/llm uv pip install whisper-normalizer   # so run.py can score agent runs; envs/llm.txt updated
/opt/p10/venvs/llm/bin/python -I agent/test_agent.py
/opt/p10/venvs/llm/bin/python -I scripts/run.py --system agent --split dev --config configs/agent_skeleton.yaml --limit 5
```

## Results

No meaningful scores: with fake tools verify always returns delta 0 and the stand-in transcripts repeat the n-best,
so the harness keeps edits it should not (on the 5 dev segments of `20261124-2118_agent_dev_agent_skeleton-lim5`
the WER rose from 6.71% to 8.05%). What the test shows: the loop runs end to end against the live vLLM, Qwen calls
all five tools with well-formed arguments (18 calls on 5 segments), every final answer met the contract, both checks
ran on every proposed edit, and a segment costs about 8.4k prompt and 300 completion tokens and 10-28 s of latency
(16 segments in parallel).

## Cost

About 40 minutes of work; the test used the shared vLLM for 30 s; no API cost.

## Problems and fixes

None in the code path. Two design gaps for agent v0 (11-25): an edit that shortens a span (replacing "X Y" by "X")
brings in no new word and so passes the evidence rule without evidence, and the n-best list that serves as evidence
includes h0 itself, so a word found anywhere in h0 counts as support. The README's evidence rule needs a sharper
reading (for example: the replacement must appear at the aligned position of an alternative, and deletions need an
alternative without the deleted words).

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_B_agent-skeleton.log` | `exp/worklogs/20261124_B_agent-skeleton.log` | 941 B | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

11-25: the tool server (`asr/server.py`: listen_full, listen_span with Whisper large-v3, verify with
`OwsmCtc.ctc_logp`, plus the two kb tools), then agent v0 with real tools, B1-Q and B1-F on dev. Run the agent and
B1 from the llm env; the tool server from the audio env. vLLM must be running with `VLLM_USE_FLASHINFER_SAMPLER=0`.
