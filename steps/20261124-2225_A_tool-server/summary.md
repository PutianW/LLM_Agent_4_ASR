# Tool server: listen_full, listen_span, verify, lookup_terms, search_docs

| Field | Value |
|---|---|
| Step | `20261124-2225_A_tool-server` |
| Track | A |
| Status | done |
| Saved | 2026-11-24 22:25 UTC |
| Code | `a960243` |
| Runs | none |

## What was done

Wrote `asr/server.py`, the FastAPI tool server of README's System table (CLAUDE.md, Shared services), and started
it in the tmux session `services` (window `tool`), logging to /opt/p10/exp/services/tool.log. It loads OWSM-CTC v4
(asr/frontend.py's OwsmCtc), Whisper large-v3 in fp16 and the bge-small RAG embedder once, and serves listen_full,
listen_span, verify, lookup_terms and search_docs at POST /tool/<name> ({utt_id, ...} -> {ok, result, latency_s, gpu_s,
cache_hit}) and GET /health; redecode_with_hints stays a stretch goal. listen_span crops the span's audio with 0.75 s
of context inside the segment, rejects hallucination-like output, and returns the h0 words its audio covers so that the
harness can align it; verify returns delta = CTC log-likelihood of h0 with the edit minus that of h0 (both tokenized from
text), plus the CTC confidences of the new and the replaced words. Responses are cached per (tool, utt_id, arguments);
GPU work is serialized per model; the log has one line per call without any text.

## How to reproduce

```bash
# tmux session services, window tool
export HF_HOME=/opt/p10/models/hf HF_HUB_OFFLINE=1 PYTHONUNBUFFERED=1
/opt/p10/venvs/audio/bin/python -I asr/server.py 2>&1 | tee -a /opt/p10/exp/services/tool.log
curl -s 127.0.0.1:8100/health
```

## Results

No scores. Start-up 17.5 s (OWSM 12.6 s, Whisper 1.1 s, bge 0.5 s); 6,970 segments known. Calls served so far
(smoke tests plus the agent v0 dev run `20261124-2214_agent_dev_agent_v0`), mean latency per uncached call:

| Tool | Calls | Mean latency |
|---|---|---|
| listen_full | 4 | 1.260 s |
| listen_span | 150 | 0.373 s |
| lookup_terms | 1009 | 0.001 s |
| search_docs | 5 | 0.026 s |
| verify | 1088 | 0.143 s |

18 further calls were answered from the cache. Smoke test on a dev segment: Whisper heard a misrecognized CFO
name correctly only with the name as a hint, and with hints it also wrote a hint word that was never said (so hinted
output is no evidence for its hints, as the harness requires); verify scored the right name fix at delta -7.1 and a
nonsense edit at -76.5 (OWSM prefers its own output, so tau must be negative: provisional -10, tuned on dev on 11-26).

## Cost

About 40 minutes of work. The server holds about 8 GB of GPU memory next to vLLM's 23 GB; its GPU time is counted
per call (gpu_s) and summed into the agent runs. No API cost.

## Problems and fixes

Whisper's decoder takes at most 448 tokens including the prompt: max_new_tokens is 440 minus the prompt's tokens.
Whisper may write a hint word that is not in the audio (seen on dev): kept, and excluded as evidence by the harness.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/tool.log` | `/opt/p10/exp/services/tool.log` | 242 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

After a pushed change to asr/ or kb/, pull in this clone and restart the window `tool` (CLAUDE.md). The server reads
cache/frontend/<split>.jsonl and refuses a segment whose window differs from the manifest. Batching Whisper requests
would speed up agent runs that call listen_full often.
