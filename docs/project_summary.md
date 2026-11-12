# P10 — Listen, then Verify: an LLM agent with audio tools for ASR entity correction

*Short English summary of [PLAN.md](../PLAN.md) (plan v3, 2026-11-12). If this file and PLAN.md disagree, PLAN.md wins. The questions for the TA meeting on 2026-11-13 are at the end.*

## Goal

ASR systems often get the rare but important words wrong: people, companies, products and domain terms. Text-only LLM correction (generative error correction, Voice Memory) cannot recover a name that is missing from the N-best list, and it often "fixes" words that were already correct.

We build a small agent that corrects only these words:

- **OWSM-CTC v4 (1B)** produces the first-pass transcript.
- **Qwen2.5-7B-Instruct** decides, utterance by utterance, whether to call audio tools: look up a context word list, re-listen with Whisper, re-decode with a domain LM, or score candidates with CTC.
- An edit is kept only if it is backed by tool evidence **and** passes an acoustic (CTC) check. Otherwise the agent abstains.

We compare it at equal compute with one-shot GER, Voice Memory, a fixed "call every tool" cascade, best-of-K sampling, and simply using a bigger ASR model (OWLS 1B/4B/9B).

## Pipeline

```text
audio ─► OWSM-CTC v4 1B: 1-best h0, N-best (CTC prefix beam), word times + confidences
                     │
   memory.md + context word list (if any)
                     ▼
        Qwen2.5-7B-Instruct, prompted ReAct (vLLM tool calling, T=0)
   lookup_terms │ listen_full │ listen_span │ redecode │ verify
                     ▼
        finish: ≤3 span edits (≤4 words each)  or  abstain
                     ▼
   deterministic gate: evidence + CTC verification, else the edit is dropped
```

1. **Front end (once per utterance).**
   - h0 = OWSM-CTC greedy output.
   - N-best from CTC prefix beam search (beam 10; the agent sees the top 5).
   - Word timestamps and confidences from CTC forced alignment.
2. **Tools.**
   - `lookup_terms`: exact, BM25 and phonetic search over the context word list.
   - `listen_full`: Whisper large-v3 on the whole utterance, optionally with hint words.
   - `listen_span`: Whisper on a cropped low-confidence span with context; hallucination-like outputs are rejected.
   - `redecode`: OWSM-CTC beam search fused with a domain BPE 4-gram KenLM at three weights; kept only if it helps on dev.
   - `verify`: full-sum CTC log-likelihood of a candidate minus that of h0 (Δ).
3. **Budget.** At most `n_audio` ∈ {0, 1, 2, 4} audio-tool calls per utterance; the main setting is 2. We report all four as a cost curve.
4. **Final gate.** Code, not the LLM, applies two checks to every edit:
   - (a) the new text appears in evidence the system actually obtained for this utterance (N-best, word list, or a tool it called);
   - (b) Δ ≥ τ₁, or Δ ≥ τ₂ when two independent model families agree.

   Thresholds are tuned per domain on dev only.

## Data

| Dataset | Role | Size and labels |
|---|---|---|
| **Earnings-21 + ConEC** | Main: financial entities | 44 earnings calls (39.3 h). ConEC adds corrected entity tags and a real per-call context word list (slides, press releases, participant names; median 691 words, with distractors). Splits by call: dev 4 calls (688 segments, 1,089 core entities), Test-A = Eval-10 (11 calls, 2,466), Test-B (29 calls, 5,734). |
| **LibriSpeech** | HyPoradise audiobook domain: rare words | test-clean 2,620 and test-other 2,939 utterances; rare words with Le et al. (2021) biasing lists (N = 100). These lists always contain the answer, so we also report a no-list condition. |
| **AMI IHM, full-corpus-ASR** | Meeting domain (TA suggestion): stress test for harmful edits | eval has 16 meetings (9.2 h) but only about 63–71 named entities, so entity results are descriptive. We do not use the scenario-only split: part of its dev/test is in OWSM's training data. |

"Core entities" are PERSON, ORG, GPE, LOC and PRODUCT. Financial acronyms such as EBITDA and GAAP are reported separately as terms.

## Baselines

| ID | System |
|---|---|
| B0 | OWSM-CTC v4 greedy (no correction) |
| B0+P | OWSM-CTC with the word list as a decoding prompt (only if it helps on dev) |
| B1 | Whisper large-v3 alone |
| B2, B2+L | OWLS 1B / 4B / 9B (the larger-ASR curve); +L = with the word list as a prompt |
| B3, B3+L | One-shot GER: Qwen rewrites from the N-best (HyPoradise-style) |
| B4, B4+L | Voice Memory, text only: learned `memory.md` + 5-best, faithful to the paper's prompt |
| B5 | Fixed cascade: every tool on every utterance, then one LLM decision |
| B6 | Best-of-K sampling of B4+L, selected by voting or by CTC (equal-compute text-only baseline) |
| Ours | The agent at `n_audio` = 0 / 1 / 2 / 4 |

## Evaluation

- **Quality.** Strict entity exact match (per type) and entity WER on Earnings; B-WER / U-WER on LibriSpeech; overall WER.
- **Harm.** Voice-Memory-style harmful edit rate (HER, utterance level), share of utterances made worse, and entity break rate.
- **Cost.** GPU-seconds per utterance, measured at batch 1 on a fixed 200-utterance subset per split, plus tool calls, LLM tokens and latency. Each baseline traces a cost–accuracy curve along its own knob (N-best size, K, model size, `n_audio`), and we compare at matched cost.
- **Pre-registered tests** (fixed before any test-set number is computed, under a git tag `freeze-v1`):
  - Primary: entity EM and HER of Ours (n_audio = 2) vs. Voice Memory + list (B4+L) on Test-A ∪ Test-B (40 calls), paired cluster bootstrap by call, Holm correction.
  - The professor's open question, whether audio tools reduce harm beyond abstention, is a 2×2 ablation {audio tools off/on} × {verification off/on} inside the same agent (experiment E2), tested on Test-A ∪ Test-B.
- **Other experiments.** Tool ablations; the OWLS scaling curve; AMI stress test; LLM size 1.5B/3B/7B; failure-mode analysis from the logs (over-trusting Whisper, prompt leakage, loops).

## Timeline (2026)

| Milestone | Date | Content |
|---|---|---|
| M0 | Nov 13 | Repo skeleton, interfaces, questions to the TA |
| M1 | Nov 19 | Data ready; dev front end; go/no-go checks (enough errors to fix? is the right answer recoverable? is the CTC score informative? does Qwen call tools reliably?) |
| M2 | Nov 25 | Tools, baselines and agent v0 running on dev; check-in with the TA |
| M3 | Dec 2 | Dev tuning done; configurations frozen |
| M4 | Dec 9 | Main test results and statistics |
| M5 | TBD (assumed mid-December) | Report and poster |

## Questions for the TA (meeting on 2026-11-13)

**Most important for us now**

1. **Data.** Is this setup OK: Earnings-21 + ConEC as the main test set, AMI IHM full-corpus-ASR only as a stress test, and LibriSpeech as our HyPoradise domain? We moved away from AMI scenario-only because four of its dev/test meetings (ES2003, TS3006, ES2014, TS3007) are in ESPnet's AMI training split, which OWSM was trained on, and its eval has only about 71 named entities.
2. **Equal compute.** Is "GPU-seconds per utterance on the same GPU, measured at batch 1 on a 200-utterance subset (FLOPs as a secondary number)" an acceptable definition?
3. **GPUs.** Which GPUs and how many GPU-hours can we use? The agent stack needs about 22–26 GB; OWLS 9B is easiest on an 80 GB card.
4. **Deliverables.** What is the final deadline, and is the deliverable a report, a poster, a presentation, or several of these?
5. **Next check-in.** Could we meet again between Nov 23 and Nov 25?

**If there is time**

6. OWSM-CTC v4 has no language model. Is a BPE-level KenLM n-gram (ESPnet `ngram_file` / `ngram_weight`) acceptable for "re-decode with a different LM weight"? If it does not help on dev, may we report it as a negative result and drop the tool?
7. "HyPoradise domains" is plural. Is LibriSpeech with audio, plus a text-only check on HyPoradise's own LibriSpeech 5-best lists, enough? Or should we add another domain (more HyPoradise text-only domains, CORAAL, or SLUE-VoxPopuli)?
8. Is it fine to skip RL? We would at most try rejection-sampling SFT + LoRA to distill the 7B agent into 1.5B/3B.
9. Is there a preprint or code for ATLAS (SLT 2026) that we can cite or build on?
10. Has your group tried OWSM-CTC v4's `text_prev` prompt for biasing toward a word list?
