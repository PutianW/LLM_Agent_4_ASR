# LLM Agent for ASR Entity Correction

Course project P10, due **2026-11-30**. This README is the project plan: v4, revised on 2026-11-12 after the TA meeting. The earlier, longer plan and the planning research notes are in the git history (commit `6482d19`).

## In one paragraph

OWSM-CTC v4 transcribes the audio. A Qwen2.5-7B-Instruct agent then looks for likely errors in names and domain terms. It collects evidence with two kinds of tools:

- ASR tools: re-listen with Whisper, re-decode with hint words, CTC re-scoring.
- Knowledge-base tools: word-list lookup and retrieval over the call's documents.

It edits only when the evidence supports the change.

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
- **RQ2:** Which matters most: the agentic flow, the tools (ASR or knowledge), or the harness?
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

**Spans and edits.** A's ASR tools and B's harness share this format.
- A **span** is a half-open range [w_start, w_end) of h0 word indices.
- An **edit** is {w_start, w_end, replacement}, with at most 4 words in the replacement.
  - w_start = w_end inserts.
  - An empty replacement deletes.
- **Word confidence** is the lowest token probability inside the word, from CTC forced alignment.
- A **low-confidence span** is a run of h0 words with confidence below θ, plus the positions where the 5-best disagree. θ is set on dev, and B1's confidence marks use the same θ.

**Harness** (deterministic code around the LLM):
- **Output contract:** when the agent stops calling tools, a final call with vLLM structured outputs (a JSON schema) returns at most 3 edits, or abstains. Invalid output gets one repair attempt, then the agent abstains.
- **Evidence rule:** an edit is kept only if its new text appears in the 5-best list or in a tool result obtained for this segment. A hinted call's output is not evidence for its own hint words.
- **Acoustic check:** an edit is kept only if Δ ≥ τ. τ is tuned on dev.
- **Loop control:** at most 8 tool calls per segment. Repeated calls are served from cache.

**What each system sees.**
- **Agent prompt:** h0 with confidence marks and the 5-best list. The agent reaches the word list only through `lookup_terms`.
- **On LibriSpeech:** `lookup_terms` searches the utterance's bias list (none in the no-list run), and `search_docs` is off.
- **Default agent:** ReAct flow, all six tools, the full harness, budget 8.
- **B1 baselines:** the same JSON output, but no evidence rule and no CTC check.

| Component | Model |
|---|---|
| First-pass ASR, CTC scoring | `espnet/owsm_ctc_v4_1B` |
| Second ASR for the listen tools | `openai/whisper-large-v3`; `whisper-large-v3-turbo` on a 24 GB GPU |
| Agent | `Qwen/Qwen2.5-7B-Instruct` |
| RAG embeddings | a small sentence-embedding model, e.g. bge-small |

## Data

| Dataset | Role | Details |
|---|---|---|
| Earnings-21 + ConEC | Main | 44 earnings calls, 39.3 h. ConEC adds corrected entity tags and, per call, a context word list (median 691 words, with distractors), the slides and press releases (PDF), and participant names. These feed `lookup_terms` and `search_docs`. Splits are by call. Dev: 4 calls (688 segments, 1,089 core entities). Test: the other 40 calls (6,134 segments, about 8,200 entities). Eval-10 (11 calls, 2,466 entities) is also reported alone. |
| LibriSpeech test-clean, test-other | Second domain (the HyPoradise audiobook domain) | 2,620 + 2,939 utterances. Rare words come with the Le et al. (2021) bias lists at N = 100. These lists always contain the answer, so we also run without a list. Dev: a fixed random 500 utterances from each of dev-clean and dev-other, with lists we build the same way. |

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
| B1-F | LLM reasoning only, stronger model: the same prompt sent to an API model (default `gemini-3.8-flash`; `gemini-4-carbon` on Eval-10 if budget allows). Runs only with the word list. Its thinking budget is the smallest that does not lower dev accuracy, then frozen. |
| Agent | Qwen2.5-7B with the tools and harness above |

## Experiments

- Every design choice is made on dev. The final configurations are frozen with a git tag before any test run, and each test configuration runs once.
- E1 runs on all test sets. E2–E4 are developed on dev; their frozen variants are reported on Earnings Eval-10.

| ID | Question | Variants | Owner |
|---|---|---|---|
| E1 | Main result | B0, B1-Q, B1-F and the agent, on Earnings test and LibriSpeech test; on LibriSpeech, B1-Q and the agent also run without a list | A+B |
| E2 | Agentic flow | (a) Fixed pipeline: for the 3 lowest-confidence spans, run `lookup_terms`, `search_docs` (span text) and `listen_span` (hints: top-5 lookups); once per segment, run `listen_full` and `redecode_with_hints` (hints: top-10 lookups); then one LLM decision, verified only by the harness's CTC check. (b) ReAct: the agent picks tools step by step (default). (c) Plan → act → verify. (d) Proposer + critic: a second LLM pass must approve each edit. | B |
| E3 | Tools | No tools (agent prompt and full harness, zero tools); ASR tools only; knowledge tools only; both (default); plus leaving out one tool at a time | A |
| E4 | Harness | Remove one piece at a time: the output contract (the agent then returns a full sentence, aligned to h0 with `edit_eval.lev_align`), the evidence rule, the CTC check. Also tool budget 8 (default) vs 16. | B |
| E5 | Error analysis | Hand-label at least 100 edits and abstentions: missed error, wrong location, no correct candidate, wrong choice, over-trusting Whisper, injected distractor, loop or format failure | A+B |

## Metrics

- **Normalization:** references, hypotheses and evidence are compared after Whisper's `EnglishTextNormalizer` (`whisper_normalizer` package), and entity spans are mapped through it. Cased, raw entity accuracy is a secondary number.
- **Main:** entity accuracy on Earnings (strict exact match per reference entity, by type). On LibriSpeech: rare-word WER (B-WER) and the WER on all other words (U-WER).
- **Also:** entity WER and overall WER. The separately scored terms get their own strict-accuracy row.
- **Harm:**
  - harmful edit rate: segments made worse ÷ segments whose WER the agent changed;
  - share of all segments made worse;
  - entity break rate: correct entities that the edits break.
- **Behaviour and cost** (reported, not optimized): tool calls, LLM tokens and latency per segment; GPU-hours; API cost.
- **Statistics:** paired bootstrap over calls (Earnings) or speakers (LibriSpeech), 10,000 resamples, plus exact McNemar on entities. `eval/edit_eval.py` has starting implementations.

## Timeline

The project is due on **2026-11-30 (Mon)**. Thanksgiving (Nov 26–27) goes to unattended test runs.

| Dates | Done when |
|---|---|
| Nov 12–15 (Thu–Sun) | AWS instance and environments up; Earnings and LibriSpeech segments, entities, word lists and documents; OWSM front end and B0 on dev |
| Nov 16–20 (Mon–Fri) | All six tools; agent v0 (ReAct + harness); B1-Q and B1-F on dev |
| Nov 21–24 (Sat–Tue) | E2–E4 on dev; final configurations chosen and frozen with the git tag by the end of Nov 24 |
| Nov 25–27 (Wed–Fri) | Test runs, unattended: E1 on all test sets, E2–E4 on Eval-10. Gemini batch jobs are submitted on Nov 25. |
| Nov 28–29 (Sat–Sun) | Statistics, error analysis (E5), figures |
| Nov 30 (Mon) | Report and poster submitted |

**If we fall behind** (for example, agent v0 does not run on dev by Nov 20), cut in this order:
1. leave-one-tool-out in E3;
2. E2 (c) and (d);
3. tool budget 16 in E4;
4. `gemini-4-carbon` on Eval-10;
5. the LibriSpeech no-list runs;
6. LibriSpeech altogether.

Never cut: E1 on Earnings, E2 (a) vs (b), E3's tool groups, E4's evidence rule and CTC check, and E5.

## Who does what

Fill in GitHub usernames: A = ____, B = ____.

- **A (audio and data):** AWS setup, data preparation, OWSM front end, ASR tools.
- **B (LLM and evaluation):** agent loop and harness, knowledge tools (lookup, RAG), LLM-only baselines, metrics and statistics.
- **Both:** error analysis and the report.

## Compute: AWS

- **Instance:** `g5.2xlarge` (1× A10G 24 GB, 8 vCPU, 32 GiB RAM) in us-east-1, with an AWS Deep Learning AMI (Ubuntu) and a 300 GB gp3 volume.
  - If 24 GB is too tight, use `g6e.xlarge`: 1× L40S 48 GB, but only 4 vCPU. It decodes about 1.4× faster per request, and its larger KV cache allows bigger batches.
- **Fitting into 24 GB** (about 22.5 GiB usable):
  - vLLM with `--gpu-memory-utilization 0.75 --max-model-len 8192`. Qwen weights take 14.2 GiB in bf16, which leaves a KV cache of about 35k tokens; 0.65 would leave none.
  - After vLLM's own CUDA context, about 5 GiB is left for a separate tool-server process.
    - OWSM-CTC (fp16, 1.9 GiB) plus `whisper-large-v3-turbo` (fp16, 1.5 GiB) fit.
    - OWSM plus full Whisper large-v3 (2.9 GiB) does not, so on 24 GB the listen tools use turbo.
  - Start the tool server before vLLM. Add `--enforce-eager` to vLLM if memory is short. Check the real numbers with `nvidia-smi` by Nov 15.
  - Another way out: `Qwen2.5-7B-Instruct-AWQ`.

The cost estimate uses on-demand prices checked on 2026-11-12.

| Item | Assumption | Estimate |
|---|---|---|
| `g5.2xlarge` at $1.212/h | 100–180 h: setup, front end (~15 h), dev runs (~40 h), test runs (~40 h), plus time it runs while we code | $120–220 |
| 300 GB gp3 at $0.08/GB-month | about 3 weeks, billed even while the instance is stopped; delete the volume after Nov 30 | ~$15 |
| Gemini API (B1-F) | `gemini-3.8-flash` at $0.75 / $3.75 per 1M input / output tokens. One test pass is 11.7k prompts × (~2k input + ~1k output tokens, thinking included): ≈ $61, or ≈ $31 with the Batch API. A few dev passes of ~1.7k prompts cost ≈ $9 each. `gemini-4-carbon` on Eval-10 costs ≈ $26 (≈ $13 Batch) at November prices. | $60–110 |
| **Total** | | **≈ $200–350** |
| Risk | instance left running 24/7 from Nov 12 to Nov 30 (~430 h) | ~$520 for the GPU alone |

- `g6e.xlarge` at $1.861/h: the same 100–180 h would cost $185–335. In practice it needs fewer hours, because it decodes faster.
- `gemini-4-carbon` costs $2 / $10 per 1M tokens until 2026-11-30, then $4 / $20. That is about $164 per full test pass (≈ $82 Batch), so it runs on Eval-10 only unless the budget allows more.
- All API runs finish before the price increases. Batch jobs can take up to a day, so the test batch goes in on Nov 25.
- Stop the instance whenever nothing is running, and set an AWS Budgets alert, e.g. at $100, $200 and $300.

## Running and monitoring experiments with Claude Code

1. **Install on the instance:** `curl -fsSL https://claude.ai/install.sh | bash`, then `claude doctor`.
2. **Log in over SSH:** run `claude`, press `c` to copy the login URL, open it in a laptop browser, and paste the code back.
3. **Work inside tmux** (`tmux new -s p10`) so sessions survive SSH drops.
4. **Follow from your phone or laptop:** run `claude remote-control` in the repo folder, then open the session from claude.ai/code or the Claude app.
   - This needs a Claude subscription login, not an API key.
   - The instance must stay on.
5. **Start long jobs yourself,** under tmux or nohup.
   - Per-segment outputs and `run.log` go to `exp/<run_id>/`.
   - `config.yaml` and `metrics.json` go to `results/<run_id>/`.
6. **Let Claude watch the jobs:**
   - ask it to monitor `tail -F exp/<run_id>/run.log | grep --line-buffered -E "Traceback|out of memory|metrics"`;
   - or use `/loop 15m check results/ and exp/ and report only failures and new metrics`. This fires only while the session is open and Claude is idle; for overnight checks use step 7.
7. **Unattended summaries:** add a cron entry like the one below. Each `claude -p` run is stateless, so a marker file tracks what was already summarized.
   - cron has a minimal `PATH`, so use the full path that `command -v claude` prints.
   - Replace `~/LLM_Agent_4_ASR` with the path of your clone; paths are case-sensitive.
   ```bash
   0 * * * * cd ~/LLM_Agent_4_ASR && ~/.local/bin/claude -p "Summarize runs in results/ and exp/ newer than exp/.last_summary and flag failures" --allowedTools "Read,Bash(find *),Bash(tail *),Bash(nvidia-smi *)" >> exp/summary.log 2>&1; touch exp/.last_summary
   ```
8. **Permissions:** in `.claude/settings.json`, pre-allow safe commands (`nvidia-smi`, `tail`, `ls`, our run scripts). Deny `rm -rf`, `git push --force`, `sudo`, and reading `.env`.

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
- Never commit audio, model weights, datasets, ConEC files or API keys. `data/`, `cache/`, `models/`, `exp/` and `.env` are git-ignored.
- Per-segment outputs and step logs go to `exp/<run_id>/`. `results/<run_id>/` holds only `config.yaml` and `metrics.json`, with no reference text.
- Tune only on dev. Run test sets only with frozen configurations.
