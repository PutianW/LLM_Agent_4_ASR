# Knowledge-base tools: lookup_terms and search_docs

| Field | Value |
|---|---|
| Step | `20261124-2122_B_kb-tools` |
| Track | B |
| Status | done |
| Saved | 2026-11-24 21:22 UTC |
| Code | `9a0409a` |
| Runs | none |

## What was done

Wrote the two knowledge-base tools of the agent (B-track stretch item of 11-24, done early). `kb/lookup.py`
(`lookup_terms`) returns the entries of the call's ConEC context word list closest to a span: exact match, fuzzy
spelling similarity (rapidfuzz) and phonetic match (Metaphone/NYSIIS, jellyfish), with phonetic matches ranked by
spelling similarity as well, since sounding alike alone is weak evidence. `kb/rag.py` (`search_docs`) builds one index
per call from its PDFs (pypdf, 80-word passages with 20 words of overlap) and its participant names, embedded with
bge-small-en-v1.5, and returns the top passages by cosine similarity. Both are libraries for the tool server
(asr/server.py, next), which runs in the audio env.

## How to reproduce

```bash
VIRTUAL_ENV=/opt/p10/venvs/audio uv pip install cryptography    # AES-encrypted PDFs; envs/audio.txt updated
HF_HUB_OFFLINE=1 /opt/p10/venvs/audio/bin/python -I kb/rag.py --build-all   # cache/rag/<call>.{json,npy}
# counts-only timing of lookup_terms over dev's words with confidence < 0.5 (scratch script, prints no words)
```

## Results

No scores (the tools are scored through the agent).
- RAG indexes: 44 calls, 5,693 passages (5,223 from PDF text, the rest participant lines); 5 calls have no PDF text.
  Build about 1.5 min on the GPU; a query takes about 10 ms.
- lookup_terms on dev's 627 h0 words with confidence below 0.5: 0.12 ms median per lookup (p95 0.61 ms), 3.1
  candidates on average.
- Spot checks on dev h0 errors (by hand, not logged because the results are ConEC words): the right list word is
  among the top 3 for misrecognized names such as the company name, a CEO's first name, an analyst's surname and the
  investor-relations head's surname; the RAG returns the right participant line for a person query.

## Cost

About 25 minutes of work; RAG build 1.5 min of GPU (bge-small is small); no API cost.

## Problems and fixes

The first index build stopped at a press release encrypted with AES (pypdf needs `cryptography` to decrypt it):
`cryptography` was added to the audio env, empty-password PDFs are decrypted, and an unreadable PDF is now skipped
with a log line instead of stopping the build. Phonetic codes alone ranked unrelated words first ("kennedy" for
"Quint"); phonetic scores now include spelling similarity.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_B_kb-tools.log` | `exp/worklogs/20261124_B_kb-tools.log` | 3 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Expose both through the tool server (`POST /tool/lookup_terms` with a span, `/tool/search_docs` with a query). Tool
results are ConEC text: they may go to outputs.jsonl but never into logs, prompts dumped to logs, or the repo.
