# LLM Agent for ASR Entity Correction

Course project P10, due **2026-11-30**. This README is the project plan: v4, revised on 2026-11-12 after the TA meeting, with the timeline rescheduled on 2026-11-24 for a team of one. The earlier, longer plan and the planning research notes are in the git history (commit `6482d19`).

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
- **Evidence rule:** an edit is kept only if every word it brings in appears in a tool result obtained for this segment or where a 5-best alternative differs from h0 (words that h0 already has are no evidence), and an edit that shortens or deletes is matched at its position by a 5-best alternative or a listen/redecode transcript aligned to h0. A hinted call's output is not evidence for its own hint words.
- **Acoustic check:** an edit is kept only if Δ ≥ τ. τ is tuned on dev.
- **Loop control:** at most 8 tool calls per segment. Repeated calls are served from cache.

**What each system sees.**
- **Agent prompt:** h0 with confidence marks and the 5-best list. The agent reaches the word list only through `lookup_terms`.
- **On LibriSpeech:** `lookup_terms` searches the utterance's bias list (none in the no-list run), and `search_docs` is off.
- **Default agent:** ReAct flow, the full harness, budget 8, and every tool that exists: the five core tools, plus `redecode_with_hints` if it gets built.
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
| Earnings-21 + ConEC | Main | 44 earnings calls, 39.3 h. ConEC adds corrected entity tags and, per call, a context word list (median 691 words, with distractors), the slides and press releases (PDF), and participant names. These feed `lookup_terms` and `search_docs`. Splits are by call. Dev: 4 calls (688 segments, 1,011 core entities). Test: the other 40 calls (6,134 segments, about 7,800 entities). Eval-10 (11 calls, 2,351 entities) is also reported alone. |
| LibriSpeech test-clean, test-other | Second domain (the HyPoradise audiobook domain); stretch goal | 2,620 + 2,939 utterances. Rare words come with the Le et al. (2021) bias lists at N = 100. These lists always contain the answer, so we also run without a list. Dev: a fixed random 500 utterances from each of dev-clean and dev-other, with lists we build the same way. |

- **Core entities** are PERSON, ORG, GPE, LOC and PRODUCT.
  - Entities that are only "the" or "and" are dropped.
  - Scored separately: COVID, COVID-19, EBITDA, GAAP, non-GAAP and SEC when tagged ORG; Q1–Q4 when tagged GPE or PRODUCT.
  - Each entity span counts once. On 471 spans ConEC kept Rev's original entity id beside its own re-tagged one; the manifests keep ConEC's id and type. `data_prep/earnings21/e21_split_counts.py` counts every id (1,089 / 2,466 / 5,734 core entities for dev / Eval-10 / Test-B).
- **Segments** are cut from ConEC word timestamps, at most 29.5 s each, with over-long sentences split.
  - The segment counts above are planning-time counts from `data_prep/earnings21/e21_split_counts.py`, which uses a 30 s merge cap and no splitting.
  - The final rule adds about 2% more segments: the manifests have 704 (dev), 1,849 (Eval-10) and 4,417 (Test-B).
- **AMI is dropped:** its eval set has only about 70 named entities.

## Baselines

| ID | System |
|---|---|
| B0 | CTC only: OWSM-CTC v4 1B greedy output |
| B1-Q | LLM reasoning only, same model. Qwen2.5-7B gets, in one prompt: h0 with confidence marks, the 5-best list and the call's word list (words only, comma-separated; at most about 5.3k tokens). No audio, no tools. |
| B1-F | LLM reasoning only, stronger model: the same prompt sent to an API model, `gemini-3.8-flash`. Runs only with the word list. Its thinking budget is the smallest that does not lower dev accuracy, then frozen. |
| Agent | Qwen2.5-7B with the tools and harness above |

## Experiments

- Every design choice is made on dev. The final configurations are frozen with a git tag before any test run, and each test configuration runs once.
- E1–E4 are developed on dev and reported on Earnings Eval-10. Test-B and LibriSpeech are stretch goals (see Timeline).
- The evidence rule and the CTC check act only on the agent's final edits, so E4's variants without them are scored from the default agent's logged edits and need no runs of their own.

| ID | Question | Variants | Track |
|---|---|---|---|
| E1 | Main result | B0, B1-Q, B1-F and the agent on Eval-10. If time allows, also on Test-B and on LibriSpeech, where B1-Q and the agent also run without a list. | A+B |
| E2 | Agentic flow | (a) Fixed pipeline: for the 3 lowest-confidence spans, run `lookup_terms`, `search_docs` (span text) and `listen_span` (hints: top-5 lookups); once per segment, run `listen_full` and, if it is built, `redecode_with_hints` (hints: top-10 lookups); then one LLM decision, verified only by the harness's CTC check. (b) ReAct: the agent picks tools step by step (default). (c) Plan → act → verify. (d) Proposer + critic: a second LLM pass must approve each edit. | B |
| E3 | Tools | No tools (agent prompt and full harness, zero tools); ASR tools only; knowledge tools only; both (default); plus leaving out one tool at a time | A |
| E4 | Harness | Remove one piece at a time: the output contract (the agent then returns a full sentence, aligned to h0 with `edit_eval.lev_align`), the evidence rule, the CTC check. Also tool budget 8 (default) vs 16. | B |
| E5 | Error analysis | Not done: not enough time. Replaced by an automatic harm analysis of the default agent's Eval-10 logs, with deterministic rules and no hand labels (`analysis/auto_errors.py`, `results/tables/auto_errors_eval10.json`). The plan was to hand-label at least 50 edits and abstentions (100 if time): missed error, wrong location, no correct candidate, wrong choice, over-trusting Whisper, injected distractor, loop or format failure | A+B |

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

The project is due on **2026-11-30 (Mon)**. Status on 2026-11-24: only the planning scripts listed under Repository exist, and implementation starts now. The team is now one member, who does both tracks (Who does what), so the work starts a day later than first planned and the rows below are compressed. From then on, progress is recorded in `steps/`, one folder per finished step. The work runs on the AWS instance with Claude Code (`CLAUDE.md` has the operating instructions).

| Day | Core deliverable: done when it runs end to end and writes `results/` |
|---|---|
| Tue 11-24 | Instance up, environments and models installed; Earnings-21 + ConEC downloaded; manifests and entities for dev, Eval-10 and Test-B; `eval/metrics.py`; OWSM front end and B0 on dev; front end on Eval-10 and Test-B overnight |
| Wed 11-25 | Tools `listen_full`, `listen_span`, `verify`, `lookup_terms` and `search_docs`; agent v0 (ReAct + harness), B1-Q and B1-F on dev |
| Thu 11-26 | θ, τ and the prompt tuned on dev; on dev, E2 (a) vs (b), E3 tool groups, and E4 without the evidence rule and without the CTC check; configurations frozen with `git tag freeze-v1` |
| Fri 11-27 | Unattended test runs on Eval-10 (E1–E4), finishing overnight if needed |
| Sat 11-28 | Statistics, tables, figures; error analysis (E5 was not done; an automatic harm analysis replaces it, see Experiments) |
| Sun 11-29 | Report and poster |
| Mon 11-30 | Final check and submission |

**Stretch goals**, attempted only once every core item of the day works:
- `redecode_with_hints`;
- Test-B for all of E1;
- LibriSpeech;
- E2 (c) and (d);
- leaving out one tool at a time;
- tool budget 16.

**Never cut:** E1 on Eval-10, E2 (a) vs (b), E3's tool groups, and E4's evidence rule and CTC check.

## Who does what

One member, PutianW, does all the work. A and B name its two tracks, which the Track columns and the step folders use:

- **A (audio and data):** AWS setup, data preparation, OWSM front end, ASR tools.
- **B (LLM and evaluation):** agent loop and harness, knowledge tools (lookup, RAG), LLM-only baselines, metrics and statistics.
- **Both tracks:** error analysis and the report.

## Compute: AWS

- **Recommended instance: `g6e.2xlarge`** in us-east-1: 1× L40S 48 GB, 8 vCPU, 64 GiB RAM, $2.24/h on-demand.
  - One GPU holds everything at full size: Qwen2.5-7B in vLLM, OWSM-CTC, Whisper large-v3 and the RAG embedder. No memory tuning is needed, which matters with one week left.
  - It decodes about 1.4× faster than an A10G and has room for many parallel requests.
  - 8 vCPU and 64 GiB RAM are enough for one or two Claude Code sessions plus data preparation.
- **Budget option: `g5.2xlarge`** (1× A10G 24 GB, 8 vCPU, 32 GiB RAM, $1.21/h). It needs the 24 GB recipe:
  - vLLM with `--gpu-memory-utilization 0.75 --max-model-len 8192`;
  - OWSM-CTC and `whisper-large-v3-turbo` in fp16 in the tool server, started before vLLM;
  - full Whisper large-v3 does not fit next to them.
- **Image and disk:** an AWS Deep Learning Base GPU AMI (Ubuntu 22.04, NVIDIA driver preinstalled), with a 200 GB gp3 root volume.
- **Quota:** one instance needs 8 vCPUs of the "Running On-Demand G and VT instances" quota in its region. We already have this; new accounts start at 0.
- **Security:** allow SSH only from your own IPs, and bind vLLM and the tool server to 127.0.0.1.

Cost for the remaining week, at on-demand prices checked in November 2026:

| Item | Assumption | Estimate |
|---|---|---|
| `g6e.2xlarge` at $2.24/h | 100–145 h: on during work hours and the unattended test runs, at most 24/7 from Nov 24 to Nov 30 | $225–325 |
| 200 GB gp3 at $0.08/GB-month | about one week; delete the volume after submission | ~$5 |
| Gemini API for B1-F, `gemini-3.8-flash` at $0.75 / $3.75 per 1M input / output tokens | ≈ $0.005 per prompt (~2k input + ~1k output tokens): ≈ $4 per dev pass, ≈ $10 on Eval-10, ≈ $23 on Test-B | $20–50 |
| **Total** | | **≈ $250–380** |

- With `g5.2xlarge`, the GPU line drops to about $120–175.
- Stop the instance whenever nothing is running, and set an AWS Budgets alert, e.g. at $100, $200 and $300.

## Working with Claude Code on the instance

The work runs in Claude Code sessions on the instance itself, because a cloud chat session cannot reach AWS. The repo carries everything a new session needs:
- this plan;
- `CLAUDE.md`, the operating instructions, which Claude Code loads at the start of every session;
- `.claude/settings.json`, the shared permission rules.

**One-time setup, done by a person (about 45 min):**
1. Launch the instance (Compute: AWS) with SSH open only to your own IP, and SSH in as `ubuntu`.
2. Create a Linux user for the work, without sudo (`sudo adduser --disabled-password <name>`), so that Claude Code cannot run sudo; keep `ubuntu` for admin tasks. Create a folder `/opt/p10` with the subfolders `data`, `cache`, `models`, `exp`, `venvs` and `python`, owned by that user.
   - In the user's `~/.bashrc`, set `HF_HOME=/opt/p10/models/hf` and `UV_PYTHON_INSTALL_DIR=/opt/p10/python`, before creating a venv, so that models and uv's Python 3.12 stay under `/opt/p10`.
3. Install the tools:
   - as `ubuntu`: `sudo apt-get install -y tmux git poppler-utils ffmpeg`;
   - as the user, uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`;
   - as the user, Claude Code: `curl -fsSL https://claude.ai/install.sh | bash`.
4. As the user, clone the repo into your home folder, and link the shared folders inside the clone: `for d in data cache models exp; do ln -s /opt/p10/$d $d; done`. Add a deploy key with write access (repo → Settings → Deploy keys), so that you can push. Put `HF_TOKEN` and `GEMINI_API_KEY` in `.env` inside the clone; it is git-ignored. Create it with `install -m 600 /dev/null .env` and fill it in an editor, so that the keys stay out of the shell history.
5. Start Claude Code.
   - The first time, run plain `claude` in the clone to log in and trust the folder, then `/exit`. To log in, press `c` to copy the login URL, open it in a laptop browser, and paste the code back.
   - Then start the working session inside tmux: `tmux new -A -s p10`, then `claude --remote-control "p10"`. If the footer shows no `/rc active`, type `/remote-control p10`.
   - Keep the default auto permission mode. Accept-edits mode would ask for approval of almost every command.
   - If Claude Code asks whether to allow reads outside the working directories, allow them. Do not choose the option that blocks such reads: a folder that only `.claude/settings.json` adds, such as `/opt/p10`, does not count for that block, so Claude would lose `data/`, `cache/`, `models/` and `exp/`.
   - Remote Control lets you follow and steer the session from claude.ai/code or the Claude app, which is handy during the Thanksgiving runs.
   - Remote Control needs a Claude subscription login, not an API key, and the instance must stay on.
6. Send the kickoff prompt below as the first message.

**Kickoff prompt:**

> Today is &lt;date&gt;. I am the only member and do both tracks. Read README.md and CLAUDE.md, check the current state (git log, `steps/`, `/opt/p10`, the shared services), and continue with the first unfinished core item of the timeline. Ask me before any step that needs sudo or a secret, or that would spend beyond the README budget.

**A second session (optional):**
- To work on both tracks at once, run a second session in a second clone of the same user (`~/p10-b`, with the same four links and with the first clone's `.env` linked in), in its own tmux session.
- Name each session's track in its kickoff: "This session works on track A only" or "track B only".
- The track-A session runs the shared services. After the track-B session pushes a `kb/` change, ask the track-A session to pull and restart the tool server.
- Two sessions use up the Claude subscription's usage limits about twice as fast.

## Repository

| Path | Content |
|---|---|
| `README.md` | This plan |
| `CLAUDE.md` | Imports this README and adds the operating instructions for Claude Code on the instance |
| `.claude/settings.json` | Shared Claude Code permissions: safe read-only commands allowed, destructive ones denied |
| `data_prep/earnings21/e21_split_counts.py` | Reproduces the Earnings-21 splits, segments and entity filter |
| `eval/edit_eval.py` | Reference metrics: entity accuracy, harmful-edit classification, B-WER/U-WER, McNemar, bootstrap |
| `scripts/save_step.py` | Saves a finished step to `steps/` (a summary and checked copies of its logs) and checks it before commit |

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
| `analysis/` | Statistics, tables and figures, written after the freeze |
| `report/` | Report and poster |
| `steps/` | One folder per finished step: `summary.md` and copies of its logs (CLAUDE.md, Step summaries) |

**Rules**
- Never commit audio, model weights, datasets, ConEC files or API keys. `data/`, `cache/`, `models/`, `exp/` and `.env` are git-ignored.
- Per-segment outputs and full run logs go to `exp/<run_id>/` on the instance. `results/<run_id>/` holds only `config.yaml` and `metrics.json`, with no reference text.
- Every finished step gets `steps/<step_id>/`: a summary and copies of its logs, checked by `scripts/save_step.py` for keys, reference text and size before they are committed.
- Tune only on dev. Run test sets only with frozen configurations.
