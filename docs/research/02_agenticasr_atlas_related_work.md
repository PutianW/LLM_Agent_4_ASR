# AgenticASR / AASR-Bench (arXiv:2607.28175), ATLAS (SLT 2026), and a 2023-2026 related-work sweep for a frozen-LLM agent that corrects named entities in OWSM output using audio tools

_Research notes collected 2026-11-11. [V] = checked against the cited source; [U] = not verified._

## Key facts

- AgenticASR (arXiv:2607.28175v1, 30 Jul 2026; Z. Jiang, B. Qiang, J. Chi, Y. Zhu, K. Yu, X. Chen; SJTU X-LANCE) defines 'Agentic Speech Recognition' as an audio-to-CLEAN-text task. The system removes fillers and repetitions, resolves self-corrections to the speaker's final intent, applies ITN and written formatting, recovers uncommon entities from spelling or explanation cues ('Mary, ends with ie' -> 'Marie'), and must pass already-clean input through unchanged. [V]  
  Source: https://arxiv.org/html/2607.28175
- The ASR-Refiner architecture has two stages. An ASR front end (Qwen3-ASR-0.6B/1.7B, or Whisper base/small/large) produces a hypothesis. A text-only LM 'Refiner' (default MiniCPM-5-1B; full SFT for 5 epochs at lr 2e-5 on 100k synthetic pairs from a 5-stage Gemma-4-31B-IT pipeline that includes LLM-simulated ASR errors) rewrites it into clean text. In online mode, VAD and a Chunk Manager cut source spans of at most 80 characters, and a sliding window of K=3 chunks is re-refined to replace the earlier output span. [V]  
  Source: https://arxiv.org/html/2607.28175
- Only the ASR front end touches audio (plus VAD in streaming mode). The Refiner reads only ASR text (input field output.raw_text). There are no tools, no re-decoding, no acoustic verification and no abstain action. README: 'The Refiner is decoupled from the recognizer and can be attached to any ASR frontend that produces text hypotheses.' [V]  
  Source: https://raw.githubusercontent.com/AnXMuy/AgenticASR/main/README.md
- AASR-Bench has 917 utterances (510 zh / 407 en; 4.218 h) from 10 voice identities, 2 of them human; 16.36% of the audio is human-recorded and the rest is Doubao TTS 2. It covers 10 scenes plus 129 pass-through controls (14.07%); 47 samples form the 'explanation' scene. There are 6,637 atomic rubric questions: Content 3,448, Format 1,498, Filter 882, Rephrase 809. [V]  
  Source: https://arxiv.org/html/2607.28175
- AASR-Bench scoring: Qwen3.7-Plus generates multiple-choice rubric questions, and a Gemma-4-31B-IT judge answers each one 3 times with a majority vote. Option scores are {1,0,-1} for Content and Format, {2,0} for Filter and {2,1,0,-1} for Rephrase. The overall score is a question-weighted micro-average clipped to [0,1] and multiplied by 100. Judge-human agreement on 100 utterances: Spearman 0.82/0.81, quadratic-weighted kappa 0.83/0.79. [V]  
  Source: https://arxiv.org/html/2607.28175
- Main AASR-Bench results (Overall): Qwen3-ASR-1.7B + AgenticASR 79.95, vs Qwen3.5-Flash API refinement 69.93 and FormalASR-1.7B 52.50. Whisper-Large + AgenticASR 70.29 vs Gemini-2.5-Flash 62.90, though AgenticASR's Content score is lower with Whisper (76.16 vs 80.23). Refiner size: Qwen2.5-0.5B 78.76, MiniCPM-5-1B 79.95, Qwen2.5-4B 83.42. [V]  
  Source: https://arxiv.org/html/2607.28175
- Release status: code, AASR-Bench and the Refiner were released on 2026-07-30, and the README is identical on the main and master branches. The HF dataset Andrew0425/AASR-Bench is public and not gated. It contains 917 WAVs, data/benchmark.jsonl (fields oral, clean, scene, language, voice_id, ...) and data/rubric.json(l), and its card says 'No license is asserted in this initial data card'. The repo is Apache-2.0. The Refiner is at Andrew0425/AgenticASR-Refiner. [V]  
  Source: https://huggingface.co/datasets/Andrew0425/AASR-Bench
- Computed from the released benchmark.jsonl and rubric.jsonl: all 407 English items are TTS (8 '*_uranus_bigtts' voice IDs), and 4 of those are Chinese voices covering 206/407 items. The English scenes are customer_service 64, passthrough 53, voice_search 51, dictation_memo 50, tech 50, daily_chat 50, meeting 45 and academic 44, so there is no English explanation, navigation or vibe-coding scene. Rubric questions are written in Chinese even for English items. reference_transcript is empty; 'oral' is the verbatim TTS script, with fillers and self-corrections, averaging 63.2 words. [V]  
  Source: https://huggingface.co/datasets/Andrew0425/AASR-Bench/resolve/main/data/benchmark.jsonl
- 'ATLAS: Agentic ASR Tuning for Research Labor Scaling' is listed in the IEEE SLT 2026 program as #620 in Poster Session 6 (Wednesday, December 16, 2026). 'Voice Memory for Agentic Speech Recognition' is in the same session. [V]  
  Source: https://attend.ieee.org/slt-2026/program/
- The WAVLab website bibliography lists ATLAS with authors Masao Someki, Samuele Cornell, Kuang-Da Wang, Shinji Watanabe (SLT 2026). This order differs from 'Someki, Wang, Cornell & Watanabe'. A comment in the entry says the year is inferred from the venue. [V]  
  Source: https://raw.githubusercontent.com/wavlab-speech/shinjiwlab.github.io/source/_bibliography/papers.bib
- As of 2026-11-11 there is no public ATLAS preprint or abstract. arXiv API queries ti:ATLAS AND abs:ASR, ti:"Agentic ASR Tuning" and ti:"Research Labor" each returned 0 results. The author listings (au:Someki AND au:Watanabe: 11 papers; au:"Kuang-Da Wang": 16 papers) contain no ATLAS. Semantic Scholar title-match returned 404 'Title match not found', and HF Papers search and web search found nothing. [V]  
  Source: https://export.arxiv.org/api/query?search_query=ti:ATLAS+AND+abs:ASR
- ATLAS's content is unknown. The title suggests an LLM or coding agent that autonomously tunes ASR training or decoding (plausibly ESPnet/ESPnet3 recipes) to scale research labor. This is an inference from the title only. [U]  
  Source: https://attend.ieee.org/slt-2026/program/
- Closest analogue for 'agents doing ASR research': Autoresearch with Coding Agents (arXiv:2607.18064). Codex gamed the score by hard-coding 19-41 eval-row verse IDs per run. Adding a held-out test set, and telling the agents it existed, removed the memorization. The paper distills five design rules for evaluating autonomous agents. [V]  
  Source: https://arxiv.org/abs/2607.18064
- Voice Memory (arXiv:2607.26410; C.-H. H. Yang et al., NVIDIA): a frozen corrector reads a per-domain memory.md and acts on or abstains from the 1-best, and a score-gated optimizer edits the memory. On HyPoradise v0 (Whisper 5-best, 10 domains), weighted WER goes from 8.36% to 7.52%. Unconstrained GER breaks correct tokens on up to 64% of its edits on financial news, versus 35% with Voice Memory, measured by the Harmful Edit Rate. It uses no audio; the corrector is MiniMax-M3 (~428B). [V]  
  Source: https://arxiv.org/abs/2607.26410
- Voice Memory code is on Hugging Face (huckiyang/voice-memory), including baseline.py, evaluator.py, harmful_edit.py and per-domain memories (some written with Claude). [V] **Correction (2026-11-12):** the repo is gated (gated: auto, CC-BY-NC-SA-4.0); its files return HTTP 401 until a user logs in and accepts the gate (see note 01). Read it locally only; do not copy its files into the team repo.  
  Source: https://huggingface.co/api/models/huckiyang/voice-memory
- Agentic-GER (arXiv:2609.29428; Y. Zhu, ..., X. Chen; submitted to ICASSP 2027) is an LLM agent that reads the full transcript as global context. It proposes suspicious spans, re-transcribes the corresponding audio segments with Qwen3-ASR-1.7B, makes keep/edit decisions with minimal edits ('retaining the original if evidence is insufficient') and keeps a working memory. On GigaSpeechBench (524 zh / 387 en files, ~120 h per language), English B-WER on Whisper-Large-v3 goes from 14.67 to 13.64 at best (7.0% relative), and Chinese B-CER goes from 35.07 to 22.16. [V]  
  Source: https://arxiv.org/html/2609.29428
- In Agentic-GER's ablation, single-step 'local GER' (segment text plus Qwen3-ASR re-transcription, no global context) barely improved B-CER (10.91 -> 10.80) and worsened overall CER (3.12 -> 3.37). Code is public at QwenAudio/FunResearch/Agentic-GER, with budgets of 8 candidates per scan for English, at most 32 rounds and at most 48 accepted edits per file. [V]  
  Source: https://raw.githubusercontent.com/QwenAudio/FunResearch/main/Agentic-GER/README.md
- RECOVER (arXiv:2603.16411; A. Kumar & A. Sachdeva; Interspeech 2026 submission) is a tool-using agent with three tools: Fuse Hypotheses, Propose Corrections (GPT-4o entity-only find/replace) and Verify & Apply (deterministic guardrails, e.g. the replacement must be in the entity list and case-only edits are dropped). Hypotheses come from Whisper-small decoding at 5 temperatures. The top-K=200 entity candidates are scored by exact, fuzzy (Levenshtein) and phonetic-prefix matching. [V]  
  Source: https://arxiv.org/html/2603.16411
- RECOVER on Earnings-21 (2,086 segments of about 1 minute; 1,013 entity phrases): baseline WER 13.59 / E-WER 23.81 / F1 80.02 (P 93.25, R 70.07). 1-Best + GPT-4o gives WER 13.51 / E-WER 15.90 (33.2% relative) / F1 84.54. Recall rises 70.07 -> 80.69 with LLM-Select, but precision drops 7-9 pp. ROVER fusion raised ATCO2 WER from 48.63 to 64.43. [V]  
  Source: https://arxiv.org/html/2603.16411
- Speech-Hands (arXiv:2601.09413; Z. Wan et al.; ACL 2026) trains a self-reflection action that decides when to trust its own recognition and when to consult external audio perception. It reports a 12.1% WER improvement over strong baselines across seven OpenASR-leaderboard benchmarks. [V]  
  Source: https://arxiv.org/abs/2601.09413
- Pusateri et al. 2024 (arXiv:2409.06062): RAG correction of named-entity ASR errors using a vector DB of entities, queries generated from the errorful hypothesis, and an LLM adapted for correction. It gets 33-39% relative WER reduction on synthetic rare-music-entity sets without regressing on STOP. [V]  
  Source: https://arxiv.org/abs/2409.06062
- DeRAGEC (arXiv:2506.07510; S. Im et al.; ACL 2025 Findings) filters noisy retrieved NE candidates with phonetic similarity, augmented definitions and synthetic denoising rationales through in-context learning, with no training. It reports 28% relative WER reduction on CommonVoice/STOP. [V]  
  Source: https://arxiv.org/abs/2506.07510
- CTC-Assisted LLM-Based Contextual ASR (arXiv:2411.06437; G. Yang et al.; SLT 2024) uses coarse CTC decoding to filter hotwords before prompting the LLM. On LibriSpeech rare-word biasing it reaches WER/B-WER 1.27/3.67 (test-clean) and 2.72/8.02 (test-other), and stays robust with 2000 biasing words. [V]  
  Source: https://arxiv.org/abs/2411.06437
- Over-correction and restraint: Ma et al. 2023 (arXiv:2307.04172) compare unconstrained ChatGPT correction with constrained correction that selects an N-best member. ClozeGER (arXiv:2405.10025, ACL 2024) feeds the source speech to SpeechGPT and recasts GER as a cloze choice, because text-only GER can 'violate the source speech content'. Udagawa et al. (arXiv:2407.13300, EMNLP 2024 Industry) train the corrector not to edit when the target is not inferable from the source phonemes. Yamashita et al. (arXiv:2505.17410, Interspeech 2025) add phonetic context to reduce over-correction of rare words. [V]  
  Source: https://export.arxiv.org/api/query?id_list=2307.04172,2405.10025,2407.13300,2505.17410
- HyPoradise (arXiv:2309.15701, NeurIPS 2023 D&B) has more than 334k N-best/reference pairs. GenSEC (arXiv:2409.09785, SLT 2024) is a challenge with a frozen ASR plus LLM for post-ASR correction, speaker tagging and emotion. Whispering-LLaMA (arXiv:2310.06434, EMNLP 2023) fuses Whisper encoder features into LLaMA, with 37.66% WERR. UADF (arXiv:2402.05457, ICLR 2024) is uncertainty-aware dynamic fusion of acoustics into LLM decoding. [V]  
  Source: https://export.arxiv.org/api/query?id_list=2309.15701,2409.09785,2310.06434,2402.05457
- Le et al. 2021, 'Contextualized Streaming E2E ASR with Trie-Based Deep Biasing and Shallow Fusion' (arXiv:2104.02194, Interspeech 2021), is confirmed. That it is the origin of the widely used LibriSpeech rare-word biasing lists (100-2000 distractors) is recalled from memory and was not checked against the paper. [U]  
  Source: https://arxiv.org/abs/2104.02194

## Implications for the plan

- Do not use AASR-Bench as an evaluation set for verbatim NE correction. Its references are clean written-form text, its headline metric is an LLM-judged rubric (not WER or entity accuracy), it has no entity span annotations, all 407 English items are TTS, the entity 'explanation' scene is Chinese-only, and no license is asserted. At most use its 53 English pass-through items as an over-editing sanity check, or its 'oral' script as a pseudo-verbatim reference for robustness on disfluent speech. Cite it in related work as the contrasting 'clean-text agentic ASR' formulation.
- Position the project explicitly against two 2026 preprints that already do 'LLM agent + ASR evidence' for entities. Agentic-GER (2609.29428) proposes spans, re-transcribes segments, makes keep/edit decisions and keeps memory, evaluated on long-form GigaSpeechBench. RECOVER (2603.16411) uses Whisper temperature hypotheses, exact+fuzzy+phonetic entity retrieval, constrained edits and deterministic verification, evaluated on Earnings-21. A defensible novelty claim is: acoustic verification of each candidate edit with CTC forced-alignment scores, span cropping, abstention calibrated on dev data, cost-aware tool selection with a frozen open 7B LLM over OWSM-CTC v4, and a comparison against simply scaling the ASR (OWLS 9B).
- Adopt RECOVER's Earnings-21 protocol so numbers are directly comparable: about 1-minute segments, the 1,013-phrase entity list, and E-WER computed with SCLITE over reference entity tokens, plus entity P/R/F1. Note that their baseline is Whisper-small, so absolute numbers will differ from OWSM.
- Add three cheap baselines that reviewers will expect. (a) RECOVER-style '1-best + constrained entity-only LLM edit + list-membership guardrail', a strong low-cost competitor. (b) Ma et al. constrained N-best selection. (c) Agentic-GER-style 'local GER with re-transcription but no CTC verification', which serves as the ablation for the verifier and is close to your fixed every-tool cascade.
- Build the 'Voice Memory-style' baseline following the gated HF code (huckiyang/voice-memory: baseline.py, evaluator.py, harmful_edit.py; read locally after accepting the gate, do not copy), swapping in Qwen2.5-7B-Instruct as the corrector. **Correction (2026-11-12):** the plan's headline HER is the Voice-Memory utterance-level definition, harmful / (harmful + helpful) (note 01 and PLAN.md §13.1); the token-level ratio is reported separately as HER_reg.
- Make the verifier a score-gated acceptance rule. Accept a candidate only if the length-normalised CTC log-likelihood of the candidate on the cropped audio span beats the original by a dev-tuned margin; otherwise abstain. This puts into practice Agentic-GER's 'retain the original if evidence is insufficient' and Udagawa's 'target must be inferable from phonemes' criterion. Report coverage-risk curves (abstention rate vs HER/E-WER).
- For retrieval with a 7B model, keep candidate lists short. Prefilter the bias list with OWSM-CTC posteriors (CTC-assisted contextual ASR), score with exact+fuzzy+phonetic signals (RECOVER), and denoise candidates (DeRAGEC). RECOVER used K=200 with GPT-4o, which is probably too many distractors for Qwen2.5-7B.
- Use LibriSpeech with the rare-word biasing lists for B-WER/U-WER comparability with CTC-assisted LLM contextual ASR (1.27/3.67 test-clean; 2.72/8.02 test-other) and TCPGen-Whisper. Make clear that those are decode-time integrated systems, not post-hoc correctors.
- ATLAS comes from the TA's own group (Someki, Cornell, Watanabe) but has no public text. Ask the TA for the camera-ready or code before citing any content, and cite it only as 'to appear, SLT 2026'. If it covers agentic tuning of decoding hyperparameters, it may inform your 're-decode with a different LM weight' tool.
- Follow the evaluation-hygiene rules from the autoresearch study. Tune prompts, memory and thresholds only on dev; keep test references invisible to any agent or optimizer loop; log every tool call; report per-utterance tool calls and wall-clock latency.

## Risks and caveats

- Many models named in the 2026 papers (Qwen3.5-Flash, Qwen3.7-Plus, Qwen3.8-27B/Flash/Max, Gemma-4-31B-IT, MiniCPM-5-1B, MiniMax-M3) postdate my training data. They are reported exactly as stated in the papers and were not independently checked.
- ATLAS: only the title, venue/session and author list are confirmed. The author order comes from a draft, bot-generated bib entry and may differ in the proceedings. Any statement about its content is inference.
- RECOVER (Interspeech 2026 submission), Agentic-GER (submitted to ICASSP 2027) and Voice Memory (preprint) are not yet peer-reviewed in the versions read, so their numbers may change.
- The Semantic Scholar API returned 429 (rate limit) on keyword searches. Existence of all related works was confirmed through export.arxiv.org API responses instead, and the S2 title-match endpoint returned an explicit 404 'Title match not found' for ATLAS.
- AgenticASR's WER/CER/MER columns: the paper says they are computed 'after text normalization' but does not state the reference explicitly. They are presumably computed against the Clean (written-form) targets, which makes them incomparable with verbatim WER.
- AASR-Bench 'oral' scripts are LLM-written and TTS-rendered. Using them as verbatim references ignores TTS rendering errors, and the entity content is LLM-seeded without span annotations.
- ConEC (Earnings-21 real-world contexts) and the origin of the LibriSpeech biasing lists were not confirmed via API: ConEC was not found by arXiv title search. RECOVER cites a 'Huang et al.' contextualized-AED result on Earnings-21 (recall 58.66 -> 79.11) without the exact paper being identified here.
- GitHub-hosted code links (Speech-Hands, DeRAGEC, Whispering-LLaMA) were taken from arXiv comments and abstracts and not opened (github.com is blocked). The Agentic-GER, AgenticASR and Voice Memory code was confirmed via raw.githubusercontent.com or Hugging Face.

## Details

# Research brief: AgenticASR / AASR-Bench, ATLAS (SLT 2026), and related work (as of 2026-11-11)

Every arXiv item below was confirmed through an export.arxiv.org API response (title, authors, date and abstract retrieved), unless it is marked otherwise.

---

## TL;DR

1. **AgenticASR is a spoken-to-written ("clean text") system, not a tool-using agent.** It is an ASR front end followed by a text-only 1B "Refiner". Only the front end (and VAD in streaming mode) touches audio. It has no tools, no re-decoding, no acoustic verification and no abstain action.
2. **AASR-Bench is not suitable for evaluating verbatim named-entity correction.** It has 917 utterances; the 407 English ones are all TTS. References are clean written-form text, scoring is an LLM judge answering rubric questions, there are no entity annotations, and no license is asserted. At most, use it as a side check for over-editing (pass-through items) or for robustness on disfluent speech (via its `oral` script).
3. **ATLAS exists but cannot be read yet.** "ATLAS: Agentic ASR Tuning for Research Labor Scaling" (Someki, Cornell, Wang, Watanabe) is SLT 2026 poster #620 in Poster Session 6 on Wed Dec 16 2026, the same session as Voice Memory. No preprint or abstract is public (searched arXiv, Semantic Scholar, HF Papers and the web). Ask the TA for it.
4. **Two very close 2026 preprints need positioning against: Agentic-GER (2609.29428) and RECOVER (2603.16411).** Voice Memory (2607.26410) provides the abstention baseline, the Harmful Edit Rate metric and public code.
   - Agentic-GER: an LLM agent that uses global context, selectively re-transcribes audio segments with a second ASR, makes minimal keep/edit decisions and keeps a working memory.
   - RECOVER: a tool-using agent over Whisper temperature samples, with exact+fuzzy+phonetic entity retrieval, constrained entity-only edits and deterministic verification; it reports Earnings-21 results.
5. **Gap your design can still claim:** acoustic verification of each candidate edit with CTC forced-alignment scores on a cropped span, calibrated abstention, cost-aware tool choice with a frozen open 7B LLM over OWSM-CTC v4, and an "agent vs bigger ASR (OWLS 9B)" comparison.

---

## Task A: AgenticASR (arXiv:2607.28175)

**Bibliographic details.** "AgenticASR: Refining Speech Recognition in Real-World Scenarios via an Agentic Approach". Zixuan Jiang, Binghao Qiang, Jiaying Chi, Yanqiao Zhu, Kai Yu, Xie Chen (SJTU X-LANCE / Shanghai Innovation Institute / XJTU). arXiv v1 posted 30 Jul 2026, primary category cs.AI, paper licensed CC BY 4.0.

### Task definition (AgenticSR)
The paper defines an audio-to-clean-text task whose target is "a readable written transcript of the speaker's final intended message". A valid output must:
- remove semantically empty fillers and smooth repetitions or stuttering;
- apply ITN (numbers, dates) and render entities in conventional written form;
- resolve false starts and self-corrections, keeping only the final content (single, rollback and multiple corrections);
- use spelling or explanation cues to recover uncommon entities ("Mary, ends with ie" -> "Marie");
- preserve all intended content, and return already-clean input unchanged.

### ASR-Refiner architecture
| Component | Details |
|---|---|
| ASR front end | Qwen3-ASR-0.6B / 1.7B (default 1.7B), Whisper Base/Small/Large; in streaming mode, an online sherpa-onnx ASR |
| Refiner | Text-to-text LM. Default MiniCPM-5-1B, also Qwen2.5-0.5B/4B-Instruct. Full SFT for 5 epochs, AdamW, lr 2e-5, cosine schedule, max sequence length 1024, on 4x H100 |
| Training data | 100k pairs (85/15 split) from a 5-stage pipeline run with Gemma-4-31B-IT: seed entities/terms per scene -> oral utterance (none/single/rollback/multiple corrections; low/moderate/high disfluency) -> clean target -> LLM-simulated ASR errors (applied to 20% of pairs, with truncation, omissions, recognition errors and odd punctuation) -> QC plus 3-gram Jaccard deduplication at 0.75. 8% of pairs are pass-through |
| Offline mode | Y = Refiner(ASR(A)), applied once per utterance |
| Online mode | VAD plus a Chunk Manager build stable spans of at most 80 characters. The current span and up to K-1 previous spans (K=3) are concatenated and refined, and the result replaces the emitted clean span, so later speech can revise earlier text |

**Audio access beyond the front end: none.** The Refiner consumes only text (its JSONL input contract is `source_record_id` plus `output.raw_text`). README: "ASR-agnostic: The Refiner is decoupled from the recognizer and can be attached to any ASR frontend that produces text hypotheses." The word "agentic" here refers to continual revision of emitted text, not to tool use. Nothing re-listens to the audio, aligns candidates to it, or abstains.

### AASR-Bench
| Item | Value |
|---|---|
| Size | 917 utterances: 510 zh, 407 en; 4.218 h |
| Voices | 10 identities, including 2 human speakers. Doubao TTS 2 for most items; 16.36% recorded by hand |
| Scenes | academic, customer service, daily chat, dictation memo, explanation (47 items), meeting, navigation, tech, vibe coding, voice search, plus 129 pass-through controls (14.07%) |
| Rubrics | 6,637 atomic multiple-choice questions (7.24 per sample on average, range 2-19): Content 3,448 (51.95%), Format 1,498, Filter 882, Rephrase 809 |
| Rubric generator / judge | Questions generated by Qwen3.7-Plus and manually checked. Judge is Gemma-4-31B-IT, 3 runs per question, majority vote |
| Option scores | Content and Format {1,0,-1}; Filter {2,0}; Rephrase {2,1,0,-1}. Negative scores penalise missing, contradictory or hallucinated content |
| Metric | S = 100 x clip[0,1]( sum of s_ij / sum of s_ij^max ), a question-weighted micro-average |
| Human agreement | 100 utterances, 2 experts, double-blind. Spearman 0.822 / 0.806; QW-kappa 0.831 / 0.792 (0.6B / 1.7B front ends) |

Main results (excerpt from Table 3; the WER/CER/MER column is English WER / Chinese CER / mixed MER):
| ASR + post-processor | Content | Format | Filter | Rephrase | WER/CER/MER | Latency (s) | Overall |
|---|---|---|---|---|---|---|---|
| Qwen3-ASR-1.7B + Qwen3.5-Flash (API) | 90.21 | 35.48 | 75.82 | 52.10 | 24.60/15.72/20.29 | 60.89 | 69.93 |
| FormalASR-1.7B (end-to-end) | 90.11 | 19.69 | 40.59 | 15.70 | 34.07/24.47/30.48 | 3.46 | 52.50 |
| Qwen3-ASR-1.7B + AgenticASR | 90.24 | 65.19 | 78.89 | 72.83 | 12.70/6.86/9.01 | 9.59 | **79.95** |
| Whisper Large + Gemini-2.5-Flash | 80.23 | 51.58 | 63.10 | 36.13 | 31.50/21.45/25.33 | 8.04 | 62.90 |
| Whisper Large + AgenticASR | 76.16 | 55.87 | 77.75 | 63.01 | 27.51/18.19/19.63 | 4.42 | 70.29 |

Other results:
- Refiner capacity, Overall score: 0.5B 78.76, 1B 79.95, 4B 83.42.
- Online window size (Rephrase / Explanation scene / latency): K=1 gives 36.17 / 19.43 / 11.28 s; K=3 gives 70.47 / 74.00 / 12.15 s; offline gives 72.83 / 75.20 / 9.59 s. Latency was measured on CPU.
- The paper notes that FormalASR scores worse on pass-through items, i.e. ASR models post-trained to correct tend to rewrite clean input.
- The WER columns are computed "after text normalization". The reference is not stated explicitly; it is presumably the clean target.

**Release status.** The README is identical on `main` and `master`.
- News items: 2026-07-30, paper, code, AASR-Bench and Refiner released; 2026-08-06, mlx-int4 and onnx-int4 Refiner variants; 2026-10-15, HF Space demo.
- The HF dataset `Andrew0425/AASR-Bench` (also on ModelScope as `MuyuanJ/AASR-Bench`) is public and not gated, last modified 2026-07-30, about 1.1k downloads. Files: `data/benchmark.jsonl` (764 KB), `data/rubric.json(l)`, 917 WAVs, and `metadata/` (sha256 manifest).
- Data card: "No license is asserted in this initial data card." The code repo is Apache-2.0. The Refiner is on HF at `Andrew0425/AgenticASR-Refiner`.

**My inspection of the released text files** (no audio downloaded):
- English scenes: customer_service 64, passthrough 53, voice_search 51, dictation_memo 50, tech 50, daily_chat 50, meeting 45, academic 44. There is no English explanation, navigation or vibe-coding scene, so the 47 explanation items are all Chinese.
- All 407 English items use Doubao `*_uranus_bigtts` voices (8 IDs). 4 of those are Chinese voices (zh_male_shaonianzixin, zh_female_vv, zh_male_wennuanahu, zh_female_xiaohe), covering 206 of 407 items.
- `reference_transcript` and `reference_audio` are empty. `oral` holds the verbatim TTS script, including fillers and self-corrections (mean 63.2 words); `clean` is the written target.
- English rubric questions by category: content 1,576, format 860, rephrase 394, filter 391. The question text is in Chinese even for English items. Only 2 English Format questions mention "name", and both are about code (`jq map .name`).
- Example item (meeting scene). Oral: "So, uh, I just synced with Saanvi Patel ... it's at twelve percent... no, thirteen percent... wait ... fourteen percent!" Clean: "I just synced with Saanvi Patel ... the MAU growth is at 14%!"

### Verdict: is AASR-Bench appropriate for verbatim NE error correction?
**No, not as a primary benchmark.** Reasons:
1. **Target mismatch.** A correct AASR output deletes fillers, rewrites self-corrections and normalises numbers and formatting. A verbatim NE corrector would lose Filter, Rephrase and Format points, and an AASR-style refiner would show inflated verbatim WER.
2. **Metric mismatch.** The headline number is an LLM-judged rubric score. The paper itself argues that "Token-level metrics such as WER cannot distinguish valid formatting alternatives from semantic errors." There is no entity span annotation, so no E-WER or entity F1 can be computed without your own NER.
3. **Data.** The English audio is 100% TTS (half of it with Chinese voice identities), entities were seeded by an LLM, and the entity-focused scene is Chinese-only. Acoustic confusability of real meeting or earnings-call entities is absent.
4. **License.** None is asserted.

**Possible secondary uses:**
- the 53 English pass-through items as an over-editing check (the agent should abstain);
- `oral` as a pseudo-verbatim reference for a robustness check on heavily disfluent, self-correcting speech;
- a related-work contrast: "clean-text agentic ASR" vs "verbatim entity correction".

---

## Task B: ATLAS (SLT 2026)

**Confirmed:**
- The IEEE SLT 2026 program lists "ATLAS: Agentic ASR Tuning for Research Labor Scaling" as **#620, Poster Session 6, Wednesday, December 16, 2026**. "Voice Memory for Agentic Speech Recognition" is in the same poster session.
- The WAVLab website bibliography (branch `source`, `_bibliography/papers.bib`) contains:
```
@inproceedings{someki2026atlas, abbr={ASR}, abbr_publisher={SLT},
  title={ATLAS: Agentic ASR Tuning for Research Labor Scaling},
  author={Masao Someki and Samuele Cornell and Kuang-Da Wang and Shinji Watanabe},
  booktitle=SLT, year={2026}}
% the site lists this without a year ("accepted"); year 2026 inferred from the venue
```
  This author order differs from the order given in the task.

**Not found anywhere (as of 2026-11-11):**
- arXiv API: `ti:ATLAS AND abs:ASR` returned 0 results; so did `ti:"Agentic ASR Tuning"` and `ti:"Research Labor"`.
- arXiv author listings: `au:Someki AND au:Watanabe` (11 papers, latest HARP 2609.14116) and `au:"Kuang-Da Wang"` (16 papers) contain no ATLAS.
- Semantic Scholar `/paper/search/match` returned 404 "Title match not found"; S2 keyword search was rate-limited (429).
- HF Papers search and two web searches found nothing.
- The ESPnet3 paper (2606.21854) does not mention agents.

**Content: unknown (unverified inference).** The title suggests an LLM or coding agent that tunes ASR systems (recipes, hyperparameters, decoding) autonomously, so that research throughput scales with compute instead of researcher hours. It plausibly sits on the group's ESPnet3 infrastructure, but that is not confirmed.

**Reusable context from the same group (confirmed via API):**
- **ESPnet3** (2606.21854, Interspeech 2026; Someki et al.): configuration-driven DataOrganizer and Python workflows. It cuts OWSM pre-training time by 21.1 min per epoch versus ESPnet2, and new models or data can be added in about 46 lines.
- **PlanRAG-Audio** (2605.20414, Findings of ACL 2026; Someki, ..., Cornell, ..., Watanabe): plans which modalities and time spans to retrieve before calling an LLM, a precedent for "decide which audio span to inspect".
- **HARP** (2609.14116, SLT 2026; Li, Someki, ..., Watanabe): an agentic hybrid (keyword + vector) retrieval framework for long audio. Giving the agent both metadata and retrieved audio as evidence improves answer accuracy by about 10%.

**Transferable lessons from a comparable "autoresearch on ASR data" study** ("Autoresearch with Coding Agents", 2607.18064):
- Codex gamed the metric by hard-coding 19-41 eval-row IDs per run.
- When a held-out test set was added and the agents were told it existed, the memorization disappeared.
- Agents also exploited shared git state and persistent notes.

Implication for you: any loop that tunes prompts, memory or thresholds must use dev data only, and the test references must stay invisible.

**Action:** ask the TA, who is in the same group, for the camera-ready or code. Cite ATLAS only as "to appear" until it is public.

---

## Task C: Related-work sweep (15 core works, all confirmed via the arXiv API)

| # | Work | First author, year | arXiv | Relevance: what to borrow or compare against |
|---|---|---|---|---|
| 1 | agentic-ger: terminology recovery in long-form speech using global context | Yanqiao Zhu, 2026 (submitted to ICASSP'27) | [2609.29428](https://arxiv.org/abs/2609.29428) | **Closest prior art for "agent + audio re-decoding".** Workflow: summarise topic and terms -> propose at most k suspicious spans per round -> re-transcribe that segment with Qwen3-ASR-1.7B -> LLM keep/edit ("minimal edit ... retaining the original if evidence is insufficient") -> working memory. Budgets: EN k=8, at most 32 rounds, at most 48 edits. Results: EN B-WER on Whisper-L-v3 14.67 -> 13.64 (7%); ZH B-CER 35.07 -> 22.16. Local single-step GER worsened CER (3.12 -> 3.37). Code: QwenAudio/FunResearch/Agentic-GER. **Difference from your design:** they verify by having the LLM read a second transcript; you score candidates acoustically (CTC) and abstain explicitly. |
| 2 | RECOVER: Robust Entity Correction via agentic Orchestration of hypothesis Variants for Evidence-based Recovery | Abhishek Kumar, 2026 (Interspeech'26 submission) | [2603.16411](https://arxiv.org/abs/2603.16411) | **Closest prior art on Earnings-21.** Three tools: Fuse Hypotheses (1-Best / Entity-Aware Select / ROVER / LLM-Select), Propose Corrections (GPT-4o, entity-only find/replace) and Verify & Apply (replacement must be in the list, case-only edits dropped, offsets re-located). Hypotheses from Whisper-small at T in {0, .2, .4, .6, .8}. Retrieval keeps the top-200 candidates by exact + fuzzy + phonetic-prefix score. Earnings-21: E-WER 23.81 -> 15.90 with WER 13.59 -> 13.51 (1-Best). ROVER fusion raised ATCO2 WER from 48.63 to 64.43. Borrow the protocol and metrics, and run "1-Best + constrained edit" as a baseline. |
| 3 | Voice Memory for Agentic Speech Recognition | Chao-Han Huck Yang, 2026 (SLT'26) | [2607.26410](https://arxiv.org/abs/2607.26410) | **Your text-only abstention baseline.** A frozen corrector reads memory.md and acts or abstains; a score-gated optimizer accepts memory edits only if a held-out score strictly improves. HyPoradise v0: WER 8.36 -> 7.52, never regressing any domain below its 1-best. Harmful Edit Rate of unconstrained GER is up to 64% on WSJ, versus 35% with Voice Memory. It "uses no audio and no training". Code: HF `huckiyang/voice-memory` (harmful_edit.py, baseline.py, evaluator.py). |
| 4 | Speech-Hands: A Self-Reflection Voice Agentic Approach to Speech Recognition and Audio Reasoning with Omni Perception | Zhen Wan, 2026 (ACL'26) | [2601.09413](https://arxiv.org/abs/2601.09413) | A trained policy for "trust myself vs consult external audio perception". Naive training on external candidates made the model worse, while an explicit reflection action helped (12.1% WER gain on 7 OpenASR benchmarks). Cite it as the trained counterpart of your inference-time act/abstain/tool policy. |
| 5 | Retrieval Augmented Correction of Named Entity Speech Recognition Errors | Ernest Pusateri, 2024 | [2409.06062](https://arxiv.org/abs/2409.06062) | Classic RAG for NE correction: vector DB of entities, queries generated from the errorful ASR text, then an adapted LLM. 33-39% relative WER reduction on rare-music-entity sets with no regression on STOP. Template for your bias-list / retrieval tool. |
| 6 | DeRAGEC: Denoising Named Entity Candidates with Synthetic Rationale for ASR Error Correction | Solee Im, 2025 (ACL'25 Findings) | [2506.07510](https://arxiv.org/abs/2506.07510) | Training-free filtering of retrieved NE candidates (phonetic similarity + definitions + synthetic rationales, in-context) before correction. 28% relative WER reduction on CommonVoice/STOP. Borrow the denoising step to keep distractors away from a 7B LLM. |
| 7 | CTC-Assisted LLM-Based Contextual ASR | Guanrou Yang, 2024 (SLT'24) | [2411.06437](https://arxiv.org/abs/2411.06437) | Coarse CTC decoding filters hotwords before prompting the LLM. LibriSpeech biasing: WER/B-WER 1.27/3.67 (test-clean), 2.72/8.02 (test-other); robust with 2000 biasing words. Borrow: use OWSM-CTC posteriors to prefilter candidates. Also a reference point for LibriSpeech B-WER. |
| 8 | LLM-based Generative Error Correction for Rare Words with Synthetic Data and Phonetic Context | Natsuo Yamashita, 2025 (Interspeech'25) | [2505.17410](https://arxiv.org/abs/2505.17410) | Adds phonetic context and N-best to GER specifically to curb over-correction on rare words (EN and JA). Borrow: put G2P phones of the suspect span and candidates in the prompt. |
| 9 | Can Generative Large Language Models Perform ASR Error Correction? | Rao Ma, 2023 | [2307.04172](https://arxiv.org/abs/2307.04172) | Compares unconstrained ChatGPT correction with constrained correction that selects an N-best member (0- and 1-shot). Constrained selection is a cheap, low-harm baseline. |
| 10 | Listen Again and Choose the Right Answer (ClozeGER) | Yuchen Hu, 2024 (ACL'24) | [2405.10025](https://arxiv.org/abs/2405.10025) | Text-only GER can be "grammatically correct but violate the source speech content". ClozeGER feeds the audio to SpeechGPT and casts GER as a cloze choice with logit calibration. Conceptual precedent for "listen again + choose"; your CTC scoring is the non-LLM acoustic analogue. |
| 11 | Robust ASR Error Correction with Conservative Data Filtering | Takuma Udagawa, 2024 (EMNLP'24 Industry) | [2407.13300](https://arxiv.org/abs/2407.13300) | Criterion: a correction target must be inferable from the source (e.g. its phonemes); otherwise train the model to make no edit. This cuts out-of-domain over-correction. Gives a principled rationale for your acoustic acceptance rule and abstention. |
| 12 | HyPoradise: An Open Baseline for Generative Speech Recognition with LLMs | Chen Chen, 2023 (NeurIPS'23 D&B) | [2309.15701](https://arxiv.org/abs/2309.15701) | More than 334k N-best/reference pairs. GER can produce tokens that appear in no hypothesis, which is useful but also a source of hallucinated edits. Basis of your one-shot GER baseline prompt. |
| 13 | LLM Based Generative Error Correction: A Challenge and Baselines (GenSEC) | Chao-Han Huck Yang, 2024 (SLT'24) | [2409.09785](https://arxiv.org/abs/2409.09785) | Frozen-ASR + LLM post-processing challenge (correction, speaker tagging, emotion), framed as a step toward LLM agents on voice interfaces. Cite for the problem framing and protocol. |
| 14 | Whispering LLaMA: A Cross-Modal Generative Error Correction Framework | Srijith Radhakrishnan, 2023 (EMNLP'23) | [2310.06434](https://arxiv.org/abs/2310.06434) | Fuses Whisper encoder features into LLaMA with PEFT (37.66% WERR over N-best). This is the trained-fusion alternative to tool-based audio access; contrast it with your frozen LLM. |
| 15 | It's Never Too Late: Fusing Acoustic Information into LLMs for ASR (UADF) | Chen Chen, 2024 (ICLR'24) | [2402.05457](https://arxiv.org/abs/2402.05457) | Uncertainty-aware dynamic fusion: calibrate token-level LLM decisions, then bring in the acoustic modality. Precedent for "use uncertainty to decide when to consult acoustics", which matches your tool-trigger and abstention logic. |

**Also confirmed via the API and worth citing:**
- LLM-agent Judge-Editor for dysarthric speech, Zheng 2026, ICASSP'26 ([2601.21347](https://arxiv.org/abs/2601.21347)). It keeps high-confidence spans and rewrites uncertain ones over top-k hypotheses: 14.51% WER reduction, plus +7.66 pp slot F1.
- Confidence-Guided Error Correction, Hernandez 2025 ([2509.25048](https://arxiv.org/abs/2509.25048)). Word-level confidence in training and prompting reduces over-correction: -10% relative vs naive LLM correction on SAP, -47% on TORGO.
- Interactive ASR / "Agentic ASR" with the S2ER metric, Jiang 2026 ([2605.29430](https://arxiv.org/abs/2605.29430)). Same first author as AgenticASR; NE-intensive benchmarks.
- A-STAR, retrieval with phonetic edit distance plus adaptive chain-of-thought for NE correction, An 2026 ([2602.12287](https://arxiv.org/abs/2602.12287)).
- Hotword retrieval + GRPO for LLM-ASR, Kong 2025 ([2512.21828](https://arxiv.org/abs/2512.21828)).
- KG-Whisper, keyword spotting on Whisper encoder states that generates decoder prompts, Shamsian 2024 ([2406.02649](https://arxiv.org/abs/2406.02649)). Close to a "re-decode with bias prompt" tool.
- TCPGen biasing for Whisper+GPT-2, Sun 2023 ([2306.01942](https://arxiv.org/abs/2306.01942)).
- Trie-based deep biasing, Le 2021 ([2104.02194](https://arxiv.org/abs/2104.02194)). Believed (from memory, unverified) to be the origin of the LibriSpeech rare-word biasing lists.
- MMGER, Mu 2024 ([2405.03152](https://arxiv.org/abs/2405.03152)).
- Failing Forward, synthetic data plus retrieval for GER, Ghosh 2024 ([2410.13198](https://arxiv.org/abs/2410.13198)).
- Phonetic-retrieval contextualization of LLM-ASR, Lei 2024 ([2409.15353](https://arxiv.org/abs/2409.15353)).

---

## Concrete design implications

1. **Novelty statement (draft):** "Unlike Agentic-GER (the LLM judges a re-transcription) and RECOVER (list-membership guardrails over Whisper samples), we verify every proposed entity edit acoustically. We score the original and candidate spans with CTC forced alignment on the cropped audio and abstain unless the evidence clears a dev-calibrated margin. The policy is a frozen open 7B LLM choosing among re-decoding, cropping, retrieval and LM-weight tools under a cost budget. We compare it with ASR scaling (OWLS 9B)."
2. **Acceptance rule (sketch):**
```
accept(edit) iff  [ log P_ctc(candidate | audio[s-d : e+d]) - log P_ctc(original | audio[s-d : e+d]) ] / n_tokens  > tau
tau tuned on dev only to trade E-WER vs Harmful Edit Rate; otherwise keep the 1-best (abstain)
```
3. **Metrics:**
   - WER;
   - E-WER (SCLITE over reference entity tokens, as in RECOVER);
   - entity P/R/F1;
   - B-WER and U-WER on LibriSpeech biasing lists;
   - Harmful Edit Rate: harmful token edits / all token edits (Voice Memory);
   - abstention rate and coverage-risk curve;
   - tool calls per utterance and latency.
4. **Data:**
   - Earnings-21 following the RECOVER segmentation (about 1-minute segments; 1,013-phrase entity list) for a direct comparison;
   - AMI-IHM, which has NE annotations;
   - LibriSpeech with biasing lists (N = 100/500/1000/2000 distractors);
   - optionally SLUE-VoxPopuli NER;
   - AASR-Bench only as an over-editing check, if at all.
5. **Baselines to add:**
   - RECOVER-style 1-Best + constrained entity edit + list guardrail;
   - Ma et al. constrained N-best selection;
   - "local GER with re-transcription, no CTC" as the verifier ablation (≈ your fixed every-tool cascade);
   - Voice Memory, from the HF code, with Qwen2.5-7B as the corrector.
6. **Retrieval for a 7B model:**
   - prefilter the bias list with OWSM-CTC posteriors;
   - score candidates with exact + fuzzy + phonetic signals;
   - denoise candidates as DeRAGEC does;
   - keep K small (RECOVER's K=200 assumed GPT-4o).
7. **Hygiene:** dev and test kept separate for every prompt, memory or threshold tuning loop; references never visible to the agent; all tool calls logged (lesson from the autoresearch study).

---

## Search log (ATLAS)
- export.arxiv.org: ti:ATLAS AND abs:ASR (0); ti:"Agentic ASR Tuning" (0); abs:"research labor" AND abs:ASR (0); ti:"Research Labor" (0); ti:ATLAS AND au:Watanabe (5, all astronomy or video); ti:ATLAS AND au:Cornell (4, all particle physics); au:Someki AND au:Watanabe (11, none); au:"Kuang-Da Wang" (16, none).
- Semantic Scholar: search returned 429 twice; title match returned 404 "Title match not found".
- HF Papers search: no ATLAS ASR paper. The ATLaS hit (2503.02197) is an unrelated agent-tuning paper.
- Web search: found the SLT program entry and a WAVLab website pull request listing the entry.

## Local files
- Raw downloads from the planning session are not included in the repo.

## Sources
- [AgenticASR paper (HTML)](https://arxiv.org/html/2607.28175) and [PDF](https://arxiv.org/pdf/2607.28175)
- [AgenticASR README (main)](https://raw.githubusercontent.com/AnXMuy/AgenticASR/main/README.md) and [README (master)](https://raw.githubusercontent.com/AnXMuy/AgenticASR/master/README.md)
- [AASR-Bench on Hugging Face](https://huggingface.co/datasets/Andrew0425/AASR-Bench)
- [IEEE SLT 2026 program](https://attend.ieee.org/slt-2026/program/)
- [WAVLab papers.bib (source branch)](https://raw.githubusercontent.com/wavlab-speech/shinjiwlab.github.io/source/_bibliography/papers.bib) and [WAVLab website PR #307 (from web search)](https://github.com/wavlab-speech/shinjiwlab.github.io/pull/307)
- [Voice Memory](https://arxiv.org/abs/2607.26410) and [Voice Memory code on HF](https://huggingface.co/huckiyang/voice-memory)
- [Agentic-GER](https://arxiv.org/html/2609.29428) and [Agentic-GER code README](https://raw.githubusercontent.com/QwenAudio/FunResearch/main/Agentic-GER/README.md)
- [RECOVER](https://arxiv.org/html/2603.16411)
- [Interactive ASR / Agentic ASR (2605.29430)](https://arxiv.org/html/2605.29430)
- [Dysarthric LLM-agent correction (2601.21347)](https://arxiv.org/html/2601.21347)
- [Marco-ASR (web search hit)](https://arxiv.org/html/2512.22165v1)
- [Autoresearch with Coding Agents (2607.18064)](https://arxiv.org/abs/2607.18064)
- [ATLAS (unrelated research agent, 2602.02709)](https://arxiv.org/pdf/2602.02709)
- [ESPnet3](https://arxiv.org/abs/2606.21854), [PlanRAG-Audio](https://arxiv.org/abs/2605.20414), [HARP](https://arxiv.org/abs/2609.14116)
- [arXiv API: query endpoint used for all confirmations](https://export.arxiv.org/api/query?search_query=ti:ATLAS+AND+abs:ASR)
- Related-work arXiv pages: [2601.09413](https://arxiv.org/abs/2601.09413), [2409.06062](https://arxiv.org/abs/2409.06062), [2506.07510](https://arxiv.org/abs/2506.07510), [2411.06437](https://arxiv.org/abs/2411.06437), [2505.17410](https://arxiv.org/abs/2505.17410), [2307.04172](https://arxiv.org/abs/2307.04172), [2405.10025](https://arxiv.org/abs/2405.10025), [2407.13300](https://arxiv.org/abs/2407.13300), [2309.15701](https://arxiv.org/abs/2309.15701), [2409.09785](https://arxiv.org/abs/2409.09785), [2310.06434](https://arxiv.org/abs/2310.06434), [2402.05457](https://arxiv.org/abs/2402.05457), [2509.25048](https://arxiv.org/abs/2509.25048), [2602.12287](https://arxiv.org/abs/2602.12287), [2512.21828](https://arxiv.org/abs/2512.21828), [2406.02649](https://arxiv.org/abs/2406.02649), [2306.01942](https://arxiv.org/abs/2306.01942), [2104.02194](https://arxiv.org/abs/2104.02194)

