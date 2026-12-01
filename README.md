# LLM Agent for ASR Entity Correction

A tool-using LLM agent that corrects names and domain terms in speech recognition (ASR) transcripts of earnings calls.

- OWSM-CTC v4 (1B) transcribes each segment.
- A Qwen2.5-7B-Instruct agent then looks for likely errors. It gathers evidence with two kinds of tools:
  - ASR tools: re-listening with Whisper, and CTC re-scoring of a proposed edit.
  - Knowledge tools: lookup in the call's context word list, and retrieval over the call's documents.
- A deterministic harness keeps an edit only if the evidence contains its new words and the CTC check accepts it.

No model is trained or fine-tuned.

This repository holds the front end, the tool server with its knowledge tools, the data preparation, the metrics, the configuration of every system and the result summaries. It does not include the agent itself (its ReAct loop, prompts, harness and tool client), the LLM-only baselines, the experiment runner or the analysis scripts.

## Results

Core-entity accuracy is a strict exact match per entity, after Whisper's English normalizer. The 95% confidence intervals come from a paired bootstrap over calls. The other columns:

- **WER:** word error rate.
- **Worse:** segments whose WER the system raised.
- **HER** (harmful edit rate): segments made worse ÷ segments whose WER the system changed.
- **EBR** (entity break rate): entities correct in the ASR output that the system broke ÷ entities correct in the ASR output.

Eval-10 (11 calls, 1,849 segments, 2,351 core entities):

| System | Accuracy % [95% CI] | WER % | Worse | HER % | EBR % |
|---|---|---|---|---|---|
| Baseline-ASR | 67.0 [62.0, 71.5] | 9.40 | 0 | – | 0.0 |
| Baseline-Qwen | 68.2 [63.6, 72.5] | 9.75 | 551 | 62.0 | 5.0 |
| Baseline-Gemini | 87.3 [84.2, 90.1] | 8.36 | 51 | 7.5 | 0.7 |
| Agent | 71.2 [66.5, 75.0] | 9.27 | 283 | 43.3 | 1.6 |

Test-B (29 calls, 4,417 segments, 5,457 scored core entities):

| System | Accuracy % [95% CI] | WER % | Worse | HER % | EBR % |
|---|---|---|---|---|---|
| Baseline-ASR | 64.9 [60.9, 68.8] | 8.85 | 0 | – | 0.0 |
| Baseline-Qwen | 65.7 [61.8, 69.4] | 9.32 | 1,326 | 65.1 | 5.6 |
| Baseline-Gemini | 84.6 [81.1, 87.5] | 7.96 | 112 | 8.0 | 0.6 |
| Agent | 68.2 [64.1, 72.0] | 8.82 | 691 | 48.6 | 1.7 |

- The agent gains 4.2 and 3.3 points of core-entity accuracy over the ASR output without raising WER.
- It stays about 16 points below Gemini, which reads the call's whole word list without tools.
- `results/tables/` has every row, including the ablations on Eval-10, with significance tests.

## System

```text
audio ──► OWSM-CTC v4 1B ──► h0 (greedy), 5-best, word times and confidences
                 │
                 ▼
     Qwen2.5-7B-Instruct agent (vLLM tool calling, ReAct, at most 8 tool calls)
       ASR tools:        listen_full · listen_span · verify
       knowledge tools:  lookup_terms · search_docs (RAG)
                 │
                 ▼
     harness: JSON edits (≤ 3 spans) or abstain → evidence rule → CTC check
                 │
                 ▼
     corrected transcript + a log of every step
```

| Tool | Type | Returns |
|---|---|---|
| `listen_full(hints?)` | ASR | Whisper large-v3 transcript of the segment; up to 10 hint words go into its prompt |
| `listen_span(span, hints?)` | ASR | Whisper transcript of one span, with 0.75 s of context on each side; output that looks like a hallucination is rejected |
| `verify(edit)` | ASR | Δ = OWSM-CTC log-likelihood of h0 with the edit minus that of h0, plus the CTC confidence of the words |
| `lookup_terms(span)` | Knowledge | Closest entries in the call's context word list (exact, fuzzy and phonetic match) |
| `search_docs(query)` | Knowledge (RAG) | Top 3 passages of the call's slides, press releases and participant names (bge-small embeddings) |

**Tool server.**
- `asr/server.py` serves all five tools.
- `POST 127.0.0.1:8100/tool/<name>` takes a JSON object `{utt_id, ...arguments}` and returns `{ok, result, latency_s, gpu_s, cache_hit}`.
- A tool's own failure, such as bad arguments, is `ok: false`.

**Spans and edits.**
- A span is a half-open range [w_start, w_end) of h0 word indices.
- An edit `{w_start, w_end, replacement}` has at most 4 replacement words: w_start = w_end inserts, and an empty replacement deletes.
- A segment gets at most 3 edits, or abstains.

**What the agent sees.** h0 with its low-confidence words marked (word confidence below θ = 0.5), and the 5-best list. It reaches the word list only through `lookup_terms`.

**Harness.**
- **Output contract:** when the agent stops calling tools, a final call with a JSON schema (structured output) returns the edits. Invalid output gets one repair attempt, then the agent abstains.
- **Evidence rule:** an edit is kept only if every word it brings in appears in one of these:
  - a tool result for this segment;
  - a 5-best alternative, where it differs from h0.

  Words that h0 already has are no evidence. An edit that shortens or deletes must be matched at its position by a 5-best alternative or an aligned transcript. A transcript made with hint words is no evidence for those hints.
- **CTC check:** an edit is kept only if Δ ≥ τ, with τ = −15 tuned on dev.

## Baselines and experiments

- θ, τ and the prompt were tuned on dev only.
- The configurations were then frozen, and each test configuration ran once.
- The ablations ran on Eval-10.
- `configs/`, `results/` and the run ids use the codes in the table.

| Name | Code in `results/` | Config | What it is |
|---|---|---|---|
| Baseline-ASR | B0 | `b0.yaml` | The OWSM-CTC greedy output h0 |
| Baseline-Qwen | B1-Q | `b1q.yaml` | Qwen2.5-7B with one prompt: h0 with its confidence marks, the 5-best list and the call's whole word list. No audio, no tools, no checks |
| Baseline-Gemini | B1-F | `b1f.yaml` | The same prompt to `gemini-3.8-flash`, thinking budget 0 |
| Agent | E1 agent, E2 (b) | `agent_v3.yaml` | ReAct, all five tools, the full harness, budget 8 |
| Agent-Pipeline | E2 (a) | `agent_fixed.yaml` | A fixed tool sequence, then one LLM decision. Runs with the CTC check only; also rescored with the full harness |
| Agent-NoTools, Agent-ASR, Agent-KB | E3 | `agent_e3_none.yaml`, `agent_e3_asr.yaml`, `agent_e3_kb.yaml` | No tools; ASR tools only; knowledge tools only |
| Agent without the evidence rule, the CTC check or both | E4 | none | Rescored from Agent's logged edits |
| Agent without the JSON contract | E4 | `agent_e4_nocontract.yaml` | The agent writes the corrected sentence, which is aligned to h0; both checks stay |

**Error analysis.** It is counted automatically from Agent's Eval-10 logs, with deterministic rules and no manual labels (`results/tables/auto_errors_eval10.*`).

**Development configs.** `agent_skeleton.yaml` used fake tools, and `agent_v0.yaml` to `agent_v2.yaml` used earlier prompts. They ran on dev only.

## Data

The data are not included. `data_prep/earnings21/download.sh` downloads them into `data/earnings21/` from three sources:

- Earnings-21 audio: Hugging Face `Revai/earnings21`.
- Rev's text files: `revdotcom/speech-datasets`.
- ConEC (`huangruizhe/ConEC`): corrected entity tags, word timestamps, and for each call a context word list, its slides and press releases (PDF) and participant names. ConEC has no license file, so this repository contains none of its files or content.

| Split | Calls | Hours | Segments | Core entities |
|---|---|---|---|---|
| Dev | 4 | 4.0 | 704 | 1,011 |
| Eval-10 (test) | 11 | 10.2 | 1,849 | 2,351 |
| Test-B (test) | 29 | 24.3 | 4,417 | 5,459 (5,457 scored) |

**Splits.** The data are split by call:
- dev: calls 4364366, 4385388, 4375653 and 4384744;
- Eval-10: the calls in Rev's `eval10-file-metadata.csv`;
- Test-B: the other 29 calls.

**Segments.**
- They are cut at sentence ends and speaker changes, from ConEC's word timestamps.
- Each lasts at most 29.5 s, with a 0.1 s pre-roll; over-long sentences are split.
- ConEC leaves some words without timestamps. `align_untimed.py` aligns them with OWSM-CTC.

**Core entities.**
- The core types are PERSON, ORG, GPE, LOC and PRODUCT.
- Entities that are only "the" or "and" are dropped.
- Two groups are scored separately:
  - COVID, COVID-19, EBITDA, GAAP, non-GAAP and SEC, when tagged ORG;
  - Q1–Q4, when tagged GPE or PRODUCT.
- A span that ConEC tagged twice counts once.

## Metrics

`eval/metrics.py` computes the metrics, and `eval/test_metrics.py` tests it.

- **Normalization:** references, hypotheses and evidence are compared after Whisper's `EnglishTextNormalizer` (`whisper_normalizer`). Entity spans are mapped through it.
- **Accuracy:** core-entity accuracy (strict exact match, also by type), WER and entity WER. A cased, raw entity accuracy is a secondary number.
- **Harm:** HER, the share of segments made worse, and EBR.
- **Statistics:** a paired bootstrap over calls (10,000 resamples) and an exact McNemar test on the entities.

## Setup

**Hardware.** The experiments ran on one NVIDIA L40S (48 GB), on an AWS g6e.2xlarge instance.

**Software.** Python 3.12. The code in this repository runs in one environment with these packages:
- ASR: `espnet==202611`, `torch==2.14.1`, `torchaudio==2.11.1`, `transformers==5.24.1`.
- Text and retrieval: `sentence-transformers==6.3.0`, `whisper-normalizer==1.0.1`, `jiwer==4.0.0`, `rapidfuzz==3.14.6`, `jellyfish==1.3.0`, `pypdf==7.1.1`.
- Server: `fastapi==0.165.0`, `uvicorn==0.54.0`.
- Audio and data: `soundfile==0.14.0`, `librosa==1.0.1`, `datasets==5.2.0`, `huggingface-hub==2.4.0`, `numpy==2.5.5`, `pyyaml==6.0.4`.

The agent and Baseline-Qwen used Qwen2.5-7B-Instruct served by `vllm==0.33.0`.

**Models.** `espnet/owsm_ctc_v4_1B`, `openai/whisper-large-v3`, `Qwen/Qwen2.5-7B-Instruct` and `BAAI/bge-small-en-v1.5`.

**Commands.** Run these from the repository root. `data/` holds downloaded files, so the Python commands use `-I`.

```bash
bash data_prep/earnings21/download.sh                                  # Earnings-21 and ConEC
python -I data_prep/earnings21/e21_split_counts.py data/earnings21/raw # check the layout and the split counts
python -I data_prep/earnings21/align_untimed.py                        # times for untimed words (GPU)
python -I data_prep/earnings21/build_manifests.py                      # data/earnings21/{dev,eval10,testB}.jsonl
python -I asr/frontend.py --split dev --config configs/owsm_ctc.yaml --run-id <run_id>  # cache/frontend/dev.jsonl
python -I asr/server.py                                                # tool server on 127.0.0.1:8100
python -I eval/test_metrics.py
```

## Repository

| Path | Content |
|---|---|
| `asr/frontend.py` | OWSM-CTC front end: h0 (greedy), 5-best, word times and confidences, written to `cache/frontend/<split>.jsonl` |
| `asr/server.py` | Tool server: `listen_full`, `listen_span`, `verify`, `lookup_terms`, `search_docs` and `/health` |
| `kb/` | `lookup_terms` (`lookup.py`) and `search_docs` (`rag.py`), with one index per call |
| `data_prep/earnings21/` | Download, split counts, alignment of untimed words, segment manifests |
| `eval/` | Metrics, reference implementations (`edit_eval.py`) and tests |
| `configs/` | The configuration of every system |
| `scripts/runlib.py` | Helpers shared by the front end, the alignment and the tool server |
| `results/<run_id>/` | `config.yaml` and `metrics.json` of every run. A run id is `<YYYYMMDD-HHMM>_<system>_<split>_<config>` |
| `results/tables/`, `results/figures/` | Summary tables, significance tests, the automatic error analysis and figures, made by the analysis scripts (not included) |

## License

The code is under the MIT License (`LICENSE`). The data are not included. Earnings-21 and ConEC come from their own sources, under their own terms.
