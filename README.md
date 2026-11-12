# LLM Agent for ASR Entity Correction

Course project P10. This README is the project plan: v4, revised on 2026-11-12 after the TA meeting. The earlier, longer plan and the planning research notes are in the git history (commit `6482d19`).

## In one paragraph

OWSM-CTC v4 transcribes the audio. A Qwen2.5-7B-Instruct agent then looks for likely errors in names and domain terms. It collects evidence with two kinds of tools:

- ASR tools: re-listen with Whisper, re-decode with hint words, CTC re-scoring.
- Knowledge-base tools: word-list lookup and retrieval over the call's documents.

It edits only when the evidence supports the change. We train nothing: every gain must come from the agentic flow, the tools and the harness around the LLM. We measure speed and cost but do not try to lower them.

## What the TA meeting changed

1. No training or fine-tuning: only prompting and agent infrastructure, on one AWS GPU instance.
2. Cost is measured and reported, not optimized.
3. Only two kinds of baseline:
   - the CTC model alone (no larger ASR);
   - an LLM that reasons over the transcript without tools (our Qwen, and a stronger API model such as Gemini).
4. Besides ASR tools, the agent gets knowledge-base tools such as RAG.
5. The experiments study how the agentic flow, the tools and the harness change accuracy.

## Research questions

- **RQ1:** Does the tool-using agent beat the CTC output and LLM-only correction, including a stronger LLM?
- **RQ2:** What makes the difference?
  - the flow: how and when tools are called;
  - the tools: ASR or knowledge;
  - the harness: output contract, evidence and acoustic checks, self-check.
- **RQ3:** When does the agent make a transcript worse, and why?

## System

```text
audio ──► OWSM-CTC v4 1B ──► h0 (greedy), 5-best, word times and confidences
                 │
                 ▼
     Qwen2.5-7B-Instruct agent (vLLM tool calling)
       ASR tools:        listen_full · listen_span · redecode_with_hints · verify
       knowledge tools:  lookup_terms · search_docs (RAG)
                 │
                 ▼
     harness: JSON edits (≤ 3 spans) or abstain → evidence check → CTC check
                 │
                 ▼
     corrected transcript + a log of every step
```

| Tool | Type | Returns |
|---|---|---|
| `listen_full(hints?)` | ASR | Whisper transcript of the segment; optional hint words go into its prompt |
| `listen_span(span, hints?)` | ASR | Whisper transcript of one low-confidence span, cropped with 0.5–1 s of context; hallucination-like output is rejected |
| `redecode_with_hints(words)` | ASR | OWSM-CTC output re-decoded with the hint words in its text prompt (`text_prev`) |
| `verify(edit)` | ASR | Δ = CTC log-likelihood of the edited sentence minus that of h0, plus per-word alignment scores |
| `lookup_terms(span)` | Knowledge | Closest entries in the context word list (exact, fuzzy and phonetic match) |
| `search_docs(query)` | Knowledge (RAG) | Top passages from the call's documents: slides, press releases, participant names |

**Harness** (deterministic code around the LLM):
- **Output contract:** `finish` returns at most 3 span edits (≤ 4 words each), or abstains. vLLM enforces the JSON schema. Invalid output gets one repair attempt, then the agent abstains.
- **Evidence rule:** an edit is kept only if its new text appears in the 5-best list or in a tool result obtained for this segment.
- **Acoustic check:** an edit is kept only if Δ ≥ τ. τ is tuned on dev.
- **Loop control:** at most 8 tool calls per segment. Repeated calls are served from cache.
- **Self-check (optional):** before `finish`, the agent re-reads each edit against its evidence.

The default agent uses the ReAct flow, all tools and the full harness.

| Component | Model | Parameters |
|---|---|---|
| First-pass ASR, CTC scoring | `espnet/owsm_ctc_v4_1B` | 1.01B |
| Second ASR for the listen tools | `openai/whisper-large-v3`; `whisper-large-v3-turbo` on a 24 GB GPU | 1.54B; 0.81B |
| Agent | `Qwen/Qwen2.5-7B-Instruct` | 7.62B |
| RAG embeddings | a small sentence-embedding model, e.g. bge-small | ~0.03B |

## Data

| Dataset | Role | Details |
|---|---|---|
| Earnings-21 + ConEC | Main | 44 earnings calls, 39.3 h. ConEC adds corrected entity tags and, per call, a context word list (median 691 words, with distractors), the slides and press releases (PDF), and participant names; these feed `lookup_terms` and `search_docs`. Splits are by call. Dev: 4 calls (688 segments, 1,089 core entities). Test: the other 40 calls (6,134 segments, about 8,200 entities). Eval-10 (11 calls, 2,466 entities) is also reported alone. |
| LibriSpeech test-clean, test-other | Second domain (the HyPoradise audiobook domain) | 2,620 + 2,939 utterances, with 5,761 + 5,350 rare words and the Le et al. (2021) bias lists at N = 100. These lists always contain the answer, so we also run without a list. Dev: dev-clean and dev-other with lists we build the same way. |

- **Core entities** are PERSON, ORG, GPE, LOC and PRODUCT.
  - Entities that are only "the" or "and" are dropped.
  - Scored separately: COVID, COVID-19, EBITDA, GAAP, non-GAAP and SEC when tagged ORG; Q1–Q4 when tagged GPE or PRODUCT.
- **Segments** are cut from ConEC word timestamps, at most 29.5 s each, with over-long sentences split.
  - The counts above are planning-time counts from `data_prep/earnings21/e21_split_counts.py`, which uses a 30 s merge cap and no splitting.
  - The final rule adds about 1–2% more segments; entity counts stay the same.
- **AMI is dropped:** its eval set has only about 70 named entities.

## Baselines

| ID | System |
|---|---|
| B0 | CTC only: OWSM-CTC v4 1B greedy output |
| B1-Q | LLM reasoning only, same model. Qwen2.5-7B gets, in one prompt: h0 with confidence marks, the 5-best list and the call's word list (words only, comma-separated; at most about 5.3k tokens). No audio, no tools. |
| B1-F | LLM reasoning only, stronger model: the same prompt sent to an API model (default `gemini-3.8-flash`; `gemini-4-carbon` on Eval-10 if budget allows). Runs only with the word list. |
| Agent | Qwen2.5-7B with the tools and harness above |

## Experiments

Every design choice is made on dev. The final configurations are frozen with a git tag before any test run, and each test configuration runs once.

| ID | Question | Variants |
|---|---|---|
| E1 | Main result | B0, B1-Q, B1-F and the agent, on Earnings test and LibriSpeech test; on LibriSpeech, B1-Q and the agent also run without a list |
| E2 | Agentic flow | (a) fixed pipeline: run every tool once, then one LLM decision; (b) ReAct: the agent picks tools step by step (default); (c) plan → act → verify; (d) proposer + critic: a second LLM pass must approve each edit |
| E3 | Tools | No tools (= B1-Q), ASR tools only, knowledge tools only, both; plus leaving out one tool at a time |
| E4 | Harness | Remove one piece at a time (output contract, evidence rule, CTC check); tool budget 2 / 4 / 8; with and without self-check |
| E5 (optional) | Stronger backbone | The API model as the agent with the same tools; the API model with all of a call's documents in its prompt instead of RAG |
| E6 | Error analysis | Hand-label at least 100 edits and abstentions: missed error, wrong location, no correct candidate, wrong choice, over-trusting Whisper, injected distractor, loop or format failure |

## Metrics

- **Main:** entity accuracy on Earnings (strict exact match per reference entity, by type). On LibriSpeech: rare-word WER (B-WER) and the WER on all other words (U-WER).
- **Also:** entity WER and overall WER.
- **Harm:**
  - harmful edit rate: segments made worse ÷ segments whose WER the agent changed;
  - share of all segments made worse;
  - entity break rate: correct entities that the edits break.
- **Behaviour and cost** (reported, not optimized): tool calls, LLM tokens and latency per segment; GPU-hours; API cost.
- **Statistics:** paired bootstrap over calls (Earnings) or speakers (LibriSpeech), 10,000 resamples, plus exact McNemar on entities. `eval/edit_eval.py` has starting implementations.

## Timeline

The deadline is still to be confirmed; we assume mid-December 2026.

| Week | Dates | Done when |
|---|---|---|
| W1 | Nov 12–18 | AWS instance and environments up; Earnings and LibriSpeech segments and entities; OWSM front end and B0 on dev |
| W2 | Nov 19–25 | All tools; agent v0 (ReAct + harness), B1-Q and B1-F on dev |
| W3 | Nov 26 – Dec 2 | E2–E4 on dev; final configurations chosen and frozen |
| W4 | Dec 3–9 | Test runs, statistics, error analysis |
| W5 | Dec 10–16 | Report and poster |

## Who does what

- **A (audio and data):** AWS setup, data preparation, OWSM front end, ASR tools.
- **B (LLM and evaluation):** agent loop and harness, knowledge tools (lookup, RAG), LLM-only baselines, metrics and statistics.
- **Both:** error analysis and the report.

## Compute: AWS

- **Instance:** `g5.2xlarge` (1× A10G 24 GB, 8 vCPU, 32 GiB RAM) in us-east-1, with an AWS Deep Learning AMI (Ubuntu) and a 300 GB gp3 volume.
  - If 24 GB is too tight, use `g6e.xlarge`: 1× L40S 48 GB, but only 4 vCPU. It decodes about 1.4× faster per request, and its larger KV cache allows bigger batches.
  - `g6.2xlarge` (L4) is cheaper per hour, but has half the A10G's memory bandwidth, so the agent runs slower.
- **Fitting into 24 GB** (about 22.5 GiB usable):
  - vLLM with `--gpu-memory-utilization 0.75 --max-model-len 8192`. Qwen weights take 14.2 GiB in bf16, which leaves a KV cache of about 35k tokens; 0.65 would leave none.
  - After vLLM's own CUDA context, about 5 GiB is left for a separate tool-server process.
    - OWSM-CTC (fp16, 1.9 GiB) plus `whisper-large-v3-turbo` (fp16, 1.5 GiB) fit.
    - OWSM plus full Whisper large-v3 (2.9 GiB) does not, so on 24 GB the listen tools use turbo.
  - Start the tool server before vLLM. Add `--enforce-eager` to vLLM if memory is short. Check the real numbers with `nvidia-smi` in W1.
  - Other ways out: `Qwen2.5-7B-Instruct-AWQ`, or the 48 GB `g6e.xlarge`, where everything runs at full size.

Cost estimate below uses on-demand prices checked on 2026-11-12.

| Item | Assumption | Estimate |
|---|---|---|
| `g5.2xlarge` at $1.212/h | 150–250 h: setup, front end (~15 h), dev runs (~60 h), test runs (~50 h), plus time it runs while we code | $180–300 |
| 300 GB gp3 at $0.08/GB-month | about 1.5 months, billed even while the instance is stopped | ~$35 |
| Gemini API (B1-F) | `gemini-3.8-flash` at $0.75 / $3.75 per 1M input / output tokens. One test pass is 11.7k prompts × (~2k input + ~1k output tokens, thinking included): ≈ $61, or ≈ $31 with the Batch API. A few dev passes of ~1.7k prompts cost ≈ $9 each. `gemini-4-carbon` on Eval-10 costs ≈ $51 (≈ $25 Batch). | $80–150 |
| **Total** | | **≈ $300–490** |
| Risk | instance left running 24/7 for five weeks (840 h) | ~$1,000 for the GPU alone |

- `g6e.xlarge` at $1.861/h: the same 150–250 h would cost $280–465. In practice it needs fewer hours, because it decodes faster.
- `gemini-4-carbon` costs $4 / $20 per 1M tokens from 2026-12-01, so about $330 per full test pass; that is why it is limited to Eval-10.
- Flash prices double on 2027-01-01. On dev, log tokens including thinking, and cap the thinking budget before the test pass.
- Stop the instance whenever nothing is running, and set an AWS Budgets alert, e.g. at $100, $200 and $300.

## Running and monitoring experiments with Claude Code

1. **Install on the instance:** `curl -fsSL https://claude.ai/install.sh | bash`, then `claude doctor`.
2. **Log in over SSH:** run `claude`, press `c` to copy the login URL, open it in a laptop browser, and paste the code back.
3. **Work inside tmux** (`tmux new -s p10`) so sessions survive SSH drops.
4. **Follow from your phone or laptop:** run `claude remote-control` in the repo folder, then open the session from claude.ai/code or the Claude app.
   - This needs a Claude subscription login, not an API key.
   - The instance must stay on.
5. **Start long jobs yourself,** under tmux or nohup. Each job writes `results/<run_id>/` with `config.yaml`, `metrics.json` and `run.log`.
6. **Let Claude watch the jobs:**
   - ask it to monitor `tail -F results/<run_id>/run.log | grep --line-buffered -E "Traceback|out of memory|metrics"`;
   - or use `/loop 15m check results/ and report only failures and new metrics`. This fires only while the session is open and Claude is idle; for overnight checks use step 7.
7. **Unattended summaries:** add a cron entry like the one below. Each `claude -p` run is stateless, so a marker file tracks what was already summarized.
   - cron has a minimal `PATH`, so use the full path that `command -v claude` prints.
   - The repo path assumes the clone is in your home directory.
   ```bash
   0 * * * * cd ~/LLM_Agent_4_ASR && ~/.local/bin/claude -p "Summarize runs in results/ newer than results/.last_summary and flag failures" --allowedTools "Read,Bash(find *),Bash(tail *),Bash(nvidia-smi *)" >> results/summary.log 2>&1; touch results/.last_summary
   ```
8. **Permissions:** in `.claude/settings.json`, pre-allow safe commands (`nvidia-smi`, `tail`, `ls`, our run scripts). Deny `rm -rf`, `git push --force`, `sudo`, and reading `.env`.

`CLAUDE.md` imports this README, so every Claude Code session starts with the plan.

## Repository

| Path | Content |
|---|---|
| `README.md` | This plan |
| `CLAUDE.md` | One line, `@README.md`, so Claude Code loads the plan |
| `data_prep/earnings21/e21_split_counts.py` | Reproduces the Earnings-21 splits, segments and entity filter |
| `eval/edit_eval.py` | Reference metrics: entity accuracy, harmful-edit classification, B-WER/U-WER, McNemar, bootstrap |

Planned folders:

| Folder | Content |
|---|---|
| `asr/` | Front end and ASR tools |
| `kb/` | Lookup and RAG |
| `agent/` | Agent loop, prompts and harness |
| `baselines/` | B0 and B1 |
| `configs/` | Run configurations |
| `scripts/` | AWS job scripts |
| `results/` | Small summaries only |

**Rules**
- Never commit audio, model weights, datasets, ConEC files or API keys. `data/`, `cache/`, `models/` and `.env` are git-ignored.
- Tune only on dev. Run test sets only with frozen configurations.
- Commit only small result summaries without reference text.
