# Evaluation definitions for an LLM agent that corrects entity and term errors in OWSM ASR output: harmful-edit metrics, entity metrics, statistical testing, equal-compute comparison, and abstention (risk-coverage)

_Research notes collected 2026-11-11. [V] = checked against the cited source; [U] = not verified._

## Key facts

- Voice Memory (Yang, Chen, Zelasko, Chen et al., arXiv:2607.26410, submitted 2026-07-29) defines the Harmful Edit Rate (HER). The paper aligns the corrected output against the 1-best and the reference, then labels each token edit helpful (fixed a wrong token), harmful (broke a correct token) or missed. HER is 'the fraction of all token edits that are harmful'. [V]  
  Source: https://arxiv.org/abs/2607.26410 (section 3.3 in https://arxiv.org/html/2607.26410v1)
- Voice Memory numbers: static zero-shot GER is harmful on up to 0.64 of its edits on wsj (financial news), and Voice Memory lowers this to 0.35. Weighted WER over ten HyPoradise domains goes from 8.36% to 7.52% (7.47% with 3 in-context examples), and no dataset regresses below its 1-best. Zero-shot GER raises WER above the 1-best on ls_clean, ls_other and td3. [V]  
  Source: https://arxiv.org/abs/2607.26410
- Voice Memory's Recoverable Information Ratio: rho = (WER_1best - WER_corrected) / (WER_1best - WER_oracle), where the oracle is the N-best oracle. rho=1 closes the gap, rho<0 is the 'damage regime', and rho>1 means the corrector recovered tokens present in no hypothesis. [V]  
  Source: https://arxiv.org/html/2607.26410v1
- Voice Memory's reference code includes harmful_edit.py and metrics.py, which appear in the file list of the HF repo huckiyang/voice-memory. The repo is gated: an unauthenticated download returns HTTP 401, so the exact denominator of 'all token edits' could not be inspected. [V]  
  Source: https://huggingface.co/api/models/huckiyang/voice-memory
- Udagawa et al. (EMNLP 2024 Industry) measure over-correction as '%EC', the percentage of source hypotheses altered by error correction. Without data filtering, 43.0% of hypotheses were altered on average and CER worsened from 11.84 to 12.51. With their C1 filter, 22.1% were altered and CER was 11.86. [V]  
  Source: https://arxiv.org/abs/2407.13300
- HyPoradise defines two oracles. The n-best oracle o_nb is the 'WER of the best candidate in N-best hypotheses list', the upper bound for re-ranking. The compositional oracle o_cp is the 'achievable WER using all tokens in N-best hypotheses list', the upper bound for correction using elements that occur in the list. [V]  
  Source: https://arxiv.org/abs/2309.15701
- Le et al. 2021 define three metrics. WER is measured on all words. U-WER is 'unbiased WER measured on words NOT IN the biasing list'. B-WER is 'biased WER measured on words IN the biasing list'. 'Insertion errors are counted toward B-WER if the inserted word is in the biasing list and U-WER otherwise.' The stated goal is to improve B-WER without significantly degrading U-WER. [V]  
  Source: https://arxiv.org/abs/2104.02194
- Le et al. LibriSpeech biasing lists: each test utterance's list holds all reference words outside the 5,000 most common training words (which cover 90% of occurrences), plus N in {100, 500, 1000, 2000} distractors drawn from 209.2K rare training words. The lists cover 5.8K of 52.6K words in test-clean and 5.3K of 52.3K in test-other (10.6% in total). [V]  
  Source: https://arxiv.org/abs/2104.02194
- Earnings-21 reports entity performance as 'Entity WER' per NER class (Table 3), computed with fstalign against NER-tagged, manually reviewed references. It does not report exact-match accuracy. The easiest classes are DATE, ORDINAL and TIME; the hardest are FAC, ORG and PERSON. The best model (Rev ESPnet) has 11.3% overall WER, 16.6% 'Mean Entity' WER and 42.1% WER on PERSON. [V]  
  Source: https://arxiv.org/abs/2104.11348
- Earnings-21 has 44 recordings (Table 1: 7+21+5+6+5, about 39 h 16 min), drawn as 5 calls from each of 9 sectors with only 4 in Conglomerates. fstalign's synonym transforms affect about 0.3% of potential disagreements, and its text-normalization transforms affect about 5.0% of reference tokens. [V]  
  Source: https://arxiv.org/abs/2104.11348
- Jung et al. ('Spell my name') define keyword TP, FP and FN using python difflib matching blocks between the ground truth and the ASR output. TP counts keywords inside a matching block, FP counts keywords in the ASR output outside any block, and FN counts keywords in the ground truth outside any block. They report P, R and F1 and aim to raise recall 'while minimizing reduction in precision'. [V]  
  Source: https://arxiv.org/abs/2110.02791
- Husain et al. (Interspeech 2026) define entity recall as the 'fraction of ground-truth named entities correctly present in the transcript, measured via exact string match after case normalisation'. They use paired bootstrap tests (10,000 iterations, Koehn 2004) with 95% CIs. [V]  
  Source: https://arxiv.org/abs/2609.20828
- SLUE-VoxPopuli NER uses micro-averaged F1 over the unordered (entity phrase, tag) pairs predicted for each sentence, plus label-F1, which considers only the tag predictions. [V]  
  Source: https://arxiv.org/abs/2111.10367
- Nan et al. (EACL 2021) measure entity hallucination with precision-source: prec_s = N(h ∩ s)/N(h), the share of named entities in the generated text that can be found in the source. A low prec_s means severe hallucination. A multiword entity counts as a match if any n-gram of it is found. [V]  
  Source: https://arxiv.org/abs/2102.09130
- Bisani & Ney, 'Bootstrap estimates for confidence intervals in ASR performance evaluation', ICASSP 2004 (DOI 10.1109/ICASSP.2004.1326009). Its existence was confirmed via Semantic Scholar (CorpusId 14206767), and Liu & Peng cite it as the bootstrap method for ASR. [V]  
  Source: https://doi.org/10.1109/ICASSP.2004.1326009
- Liu & Peng (blockwise bootstrap) split evaluation utterances into non-overlapping blocks (e.g. by speaker) and resample whole blocks. On AMI dev+eval (25,741 utterances, 135 blocks), the standard error of the WER difference is 0.067% with the ordinary bootstrap and 0.153% with the blockwise one. Their CIs are 'around 1.5 times wider on Conversation data and 2 times wider on AMI'. In simulation with block size 30 and within-block correlation rho=0.05, ordinary-bootstrap CIs covered the truth only 78.1% of the time, against 95.2% for blockwise. [V]  
  Source: https://arxiv.org/abs/1912.09508
- Gillick & Cox, 'Some statistical issues in the comparison of speech recognition algorithms', ICASSP 1989 (DOI 10.1109/ICASSP.1989.266481), exists (checked via Semantic Scholar). It is the usual citation for the matched-pairs (MAPSSWE) test, but that attribution is from memory. [V]  
  Source: https://doi.org/10.1109/ICASSP.1989.266481
- NIST SCTK sc_stats supports '-t [ mcn | mapsswe | sign | wilc | anovar | std4 ]': the McNemar test, the Matched Pairs Sentence Segment Word Error test, the sign test, the Wilcoxon signed-rank test and ANOVA. [V]  
  Source: https://raw.githubusercontent.com/usnistgov/SCTK/master/doc/st_opt.htm
- McNemar (1947, Psychometrika, DOI 10.1007/BF02295996) is the test for paired binary outcomes. Exact two-sided p = 2*sum_{i<=min(b,c)} C(b+c,i)/2^(b+c). Computed examples: b=15, c=5 gives p=0.041; b=14, c=6 gives p=0.115. [V]  
  Source: https://doi.org/10.1007/BF02295996
- Computed 95% CI widths. For entity accuracy p=0.7, the Wilson half-width is ±8.8 points at n=100, ±6.3 at 200, ±4.0 at 500 and ±2.8 at 1000. For a paired difference with 10% discordant mentions, the half-width is ±6.2, ±4.4, ±2.8 and ±2.0 at the same n. The exact McNemar test needs a net gain of 8.0, 5.0, 3.2 and 2.2 points to reach p<0.05. Script: scripts/edit_eval.py --tables. [V]  
  Source: https://doi.org/10.1007/BF02295996 (formulas); computed locally
- Computed simulation with meeting-level heterogeneity, 16 meetings x 30 entity mentions. The true 95% half-width of the accuracy difference is ±4.2 points. A bootstrap over individual mentions gives ±2.9 (too narrow), and a cluster bootstrap gives ±4.1. With 44 calls x 12 mentions: true ±3.5, mention-level ±2.8, cluster ±3.3. [V]  
  Source: https://arxiv.org/abs/1912.09508 (method); computed locally with edit_eval.py
- Snell et al. 2024 run a 'FLOPs-matched comparison' between a small model with extra test-time compute and a 14x larger model. They use X = 6*N*D_pretrain for pretraining FLOPs and Y = 2*N*D_inference for inference FLOPs, so scaling parameters by M gives M(X+Y). Test-time compute can beat the 14x model where the small model already has non-trivial success rates. [V]  
  Source: https://arxiv.org/abs/2408.03314
- Brown et al. ('Large Language Monkeys') estimate FLOPsPerToken(ctx) ≈ 2*(NumParameters + 2*NumLayers*TokenDim*ctx). Total FLOPs = sum over prompt tokens + sum over decode tokens × NumCompletions. At a fixed FLOP budget, Llama-3-8B-Instruct 'always obtains higher coverage than the larger (and more expensive) 70B model' on MiniF2F, GSM8K and MATH. [V]  
  Source: https://arxiv.org/abs/2407.21787
- Wu et al. ('Inference Scaling Laws') frame compute-optimal inference as minimizing error E(N,T;S) subject to FLOPs(N,T;S)=C, over model size N, generated tokens T and inference strategy S. [V]  
  Source: https://arxiv.org/abs/2408.00724
- Wang et al. ('Reasoning in Token Economies') state that 'a proposed reasoning strategy should be considered effective only if its performance is better compared to a baseline of equivalent budget'. They measure budget as number of queries and total tokens, capped at 20 queries or 10k tokens per question. Chain-of-thought self-consistency beat multi-agent debate and Reflexion at equal budget. [V]  
  Source: https://arxiv.org/abs/2406.06461
- Kapoor et al. ('AI Agents That Matter') state that 'AI agent evaluations must be cost-controlled'. They plot accuracy-cost Pareto curves from 5 runs per agent (mean accuracy, mean total cost). They argue for dollar costs rather than proxies such as parameter count. A system is on the frontier if no other system is 'significantly better' on both dimensions. [V]  
  Source: https://arxiv.org/abs/2407.01502
- HAL (Holistic Agent Leaderboard, Kapoor et al. 2025) is a cost-controlled agent evaluation harness with automatic cost tracking. It ran 21,730 rollouts over 9 benchmarks and 9 models at about $40,000. [V]  
  Source: https://arxiv.org/abs/2510.11977
- Geifman & El-Yaniv 2017 define coverage phi(f,g) = E_P[g(x)], 'the probability mass of the non-rejected region'. The selective risk is computed over accepted points, and the full performance profile is the risk-coverage curve. [V]  
  Source: https://arxiv.org/abs/1705.08500
- Geifman, Uziel & El-Yaniv (ICLR 2019) define AURC(kappa,f|V_n) = (1/n) * sum over thresholds theta of r_hat(f, g_theta). For the in-hindsight optimal score, AURC(kappa*) = (1/n) * sum_{i=1}^{r_hat*n} i/(n(1-r_hat)+i) ≈ r_hat + (1-r_hat)*ln(1-r_hat). E-AURC = AURC - AURC(kappa*) is unitless and lies in [0,1]. [V]  
  Source: https://arxiv.org/abs/1805.08206
- Traub et al. 2024 define Generalized Risk(tau) = (1/N) * sum_i loss_i * I[g(x_i) >= tau], 'the joint probability of misclassification and acceptance'. AUGRC aggregates it over thresholds and is proposed to fix the flaws of AURC. [V]  
  Source: https://arxiv.org/abs/2407.01032
- ConEC (Huang et al., LREC-COLING 2024) builds contextual-ASR benchmarks from earnings calls, using real context material: slides, earnings news releases, and participant names and affiliations. These real contexts are noisier than synthesized contexts that contain the ground truth. [V]  
  Source: https://aclanthology.org/2024.lrec-main.328 (abstract via api.semanticscholar.org CorpusId:269803982)
- Rare-word and entity recall/precision are used as over-correction guards in recent GER and biasing papers. Yamashita et al. (Interspeech 2025) report 'WER / recall / precision' of rare words following Jung et al. KWS-Whisper reports entity recall for ASR and F1 for keyword spotting. [V]  
  Source: https://arxiv.org/abs/2505.17410 ; https://arxiv.org/abs/2309.09552
- Bisani & Ney's bootstrap is often summarized with a 'probability of improvement' (POI) statistic. This naming is from memory; the paper's abstract was not retrievable via Semantic Scholar. [U]  
  Source: https://doi.org/10.1109/ICASSP.2004.1326009
- MAPSSWE statistic details are from memory and were not checked against the SCTK formulas page. Segments are bounded by words both systems get right; Z_i = N_A(i) - N_B(i); W = mean(Z)/(sd(Z)/sqrt(n)) is approximately N(0,1). [U]  
  Source: https://raw.githubusercontent.com/usnistgov/SCTK/master/doc/st_opt.htm
- Whisper's encoder processes fixed 30-second log-Mel windows, so re-decoding a cropped span may cost nearly as much encoder compute as a full re-decode. This is from memory and should be measured. [U]  
  Source: https://arxiv.org/abs/2212.04356
- The AMI full-corpus eval split has only about 16 meetings, and LibriSpeech test-clean/test-other have 40/33 speakers. Both are from memory, not fetched. [U]  
  Source: https://groups.inf.ed.ac.uk/ami/corpus/

## Implications for the plan

- Classify every edit with one three-way alignment that pivots on the pre-correction text h0 (section 1.3). Derive all harm numbers from those labels: edit precision, region-level harmful-edit rate, a Voice-Memory-style token HER, the rate of breaking correct tokens, the touched rate (%EC), the made-worse fraction, and an entity 2x2 table. Report each with and without text normalization.
- Make strict alignment-based entity exact-match accuracy the primary entity metric. Add per-class Entity-WER on Earnings-21 so results compare with its Table 3, B-WER and U-WER on the LibriSpeech lists with N=100/500/1000/2000 distractors, keyword P/R/F1, and a hallucinated-entity (distractor-injection) rate as guards.
- Run the primary statistics as a paired cluster bootstrap with B=10,000, resampling AMI meetings, Earnings-21 calls (44) and speakers rather than utterances. Use exact McNemar on entity mentions and SCTK MAPSSWE as secondary checks, apply Holm correction across baselines, and add a sign test across clusters for the few-meeting AMI set.
- Pool datasets so the primary test has at least 500-1000 entity mentions. At 500 mentions with 10% discordance, only a net gain of about 3 points is detectable; treat per-dataset results as descriptive.
- Log every LLM and tool call from day one: prompt, cached and generated tokens, GPU-seconds, and wall-clock time. Compare the agent at matched GPU-seconds per utterance against GER with K samples and voting, GER with a larger N-best, and GER with a bigger LLM. Draw accuracy-cost Pareto plots with 3-5 seeds per stochastic configuration.
- Freeze the candidate-edit pool by running the agent once with abstention off, and attach a confidence to each edit (e.g. a CTC log-likelihood ratio). That makes risk-coverage curves, AURC, E-AURC and AUGRC computable. Pick the threshold on dev and report WER versus coverage with fallback to h0 (nAUGC).
- Report the Recoverable Information Ratio twice: against the OWSM N-best oracle and against a tool oracle (the union of all hypotheses the agent can see). This separates gains that come from the audio tools from gains that come from the LLM's own knowledge.
- Use one normalizer for reference, h0 and h1. For Earnings-21, consider fstalign with the released normalization so numbers stay comparable to the original paper.

## Risks and caveats

- Voice Memory's harmful_edit.py is in a gated HF repo (HTTP 401), so its exact token-edit denominator is unknown. Our token HER, B/(F+B+W), is only Voice-Memory-style and should not be compared number-for-number with their 0.64 and 0.35.
- Alignment ties with repeated words can shift region boundaries. Report the decomposition residual (it should be 0) and a pad=1 sensitivity check. The code in section 5.3 is untested.
- Earnings-21 reports Entity WER by class, not entity accuracy, and does not explain how its 'Mean Entity' row is aggregated or how insertions are attributed to entities. Any Entity-WER we report must state its insertion convention.
- B-WER cannot see false-biasing substitutions: a non-list reference word replaced by a list word counts only in U-WER. Always pair B-WER with U-WER and the hallucinated-entity or distractor-injection rate.
- The AMI eval set has few meetings (about 16, from memory), so cluster-bootstrap CIs are unstable there. Use a sign test across meetings (needs at least 13 of 16), report leave-one-meeting-out ranges, and pool datasets for the primary test.
- McNemar and MAPSSWE assume independent mentions or segments. Repeated mentions of the same entity within a meeting or call are correlated, so treat these tests as secondary to the cluster bootstrap.
- FLOPs approximations ignore memory bandwidth and prefix caching, and GPU-seconds depend on batching and the serving stack. Fix the hardware and stack, report them, and show both GPU-seconds and FLOPs. Whisper's 30-second padding (unverified) may make cropped-span re-decoding about as costly as a full re-decode.
- Best-of-K and self-consistency over free-form transcripts need a reference-free selector (voting, ROVER-style token voting, or CTC reranking). The choice of selector changes how strong this baseline is, and its cost must be counted.
- Verbatim reference conventions (Earnings-21 transcribes fillers and false starts) and formatting differences can make LLM corrections look harmful. Report harm both normalized and raw.
- Several method details are marked unverified ([M]) and should be checked before the final write-up: the probability-of-improvement name, the MAPSSWE statistic, the design-effect formula, dataset cluster counts, and Qwen model sizes.

## Details

# Evaluation definitions for an entity-correcting ASR agent (OWSM-CTC v4 1-best, corrected by a Qwen2.5-7B-Instruct agent with audio tools)

**Legend**
- [V] = checked this session against the primary source: arXiv API metadata plus HTML or PDF full text, the Semantic Scholar API, or raw GitHub.
- [M] = from memory, not checked.
- [C] = computed by our own stdlib-only script, `scripts/edit_eval.py`. Run `python3 -I edit_eval.py` for the worked examples and `--tables` for the CI tables and simulation.
- [P] = our proposal, with no literature claim.

Downloaded sources are under `(local download cache, not included)`.

---
## 0. Metric suite at a glance

| Question | Primary | Secondary | Resampling unit |
|---|---|---|---|
| Does it fix entities and terms? | Entity exact-match accuracy EM (alignment-based), overall and per class | Entity-WER (Earnings-21 style), B-WER (LibriSpeech lists), keyword P/R/F1, lenient entity recall | meeting (AMI), call (Earnings-21), speaker (LibriSpeech, SLUE-VoxPopuli) |
| Does it break things? | utterance made-worse fraction W-, region-level harmful-edit rate HER_reg, entity break rate b/(a+b) | token HER (Voice-Memory style), correct-token break rate CBR, U-WER, hallucinated-entity rate | same |
| Overall accuracy | WER (one normalizer for r, h0, h1) and ΔWER | RIR rho against the N-best oracle and against a tool oracle | same; MAPSSWE as a cross-check |
| Abstention quality | risk-coverage curve, AURC and E-AURC on edit decisions; AUGRC | WER versus coverage with fallback to h0 (nAUGC); coverage at HER <= x | same |
| Efficiency | budget-matched EM at equal GPU-seconds per utterance; Pareto frontier | TFLOPs per utterance, LLM tokens, number of tool calls, p50/p95 latency | runs x clusters |

---
## 1. Harmful edits

### 1.1 Literature anchors

**Voice Memory** (Yang, Chen, Zelasko, Chen et al., arXiv:2607.26410, 2026) [V]
- Section 3.3 definition: "WER reports whether a correction helped, not why. We add the Harmful Edit Rate (HER). We align [the corrected output] against [the 1-best] and the reference, then label each token edit as helpful (fixed a wrong token), harmful (broke a correct token), or missed. HER is the fraction of all token edits that are harmful."
- Abstract: unconstrained GER over-corrects, "breaking correct tokens on up to 64% of its edits on financial news [wsj], and Voice Memory reduces this rate to 35%".
- Weighted WER over ten HyPoradise domains drops from 8.36% to 7.52% (7.47% with 3 in-context examples), "without regressing any dataset below its 1-best baseline".
- Zero-shot GER raises WER above the 1-best on ls_clean, ls_other and td3.
- Framing quote: "at sub-2% WER, the question is no longer whether the model can fix an error, but whether it should modify the hypothesis at all."
- Recoverable Information Ratio: **rho = (WER_1best - WER_yhat) / (WER_1best - WER_oracle)**. rho=1 closes the gap to the N-best oracle; rho<0 is the "damage regime"; rho>1 means the corrector recovered tokens that appear in no hypothesis.
- The reference code (`harmful_edit.py`) is listed in the HF repo `huckiyang/voice-memory`, but the repo is gated (HTTP 401). Their exact denominator for "all token edits" therefore could not be checked.

**Udagawa et al.** (EMNLP 2024 Industry, arXiv:2407.13300) [V]
- Definition: "To quantify the degree of overcorrection, we also measure the percentage of source hypotheses altered after EC (%EC)."
- Without data filtering, 43.0% of hypotheses are altered and CER worsens from 11.84 to 12.51.
- With their C1 filter, 22.1% are altered and CER is 11.86.
- They also count the test sets on which correction helps; in an appendix run with another LLM, combining both filters improved CER on 18 of 21 sets.

**SoftCorrect** (Leng et al., AAAI 2023, arXiv:2212.01039) [V, paraphrase]
- Motivates error detection so that only incorrect tokens get modified; otherwise correct tokens are changed.

**Keyword and rare-word precision as an over-correction guard**
- Jung et al., "Spell my name" (arXiv:2110.02791) [V].
- Yamashita et al., Interspeech 2025 (arXiv:2505.17410) [V]: report "WER / recall / precision" of rare words following Jung et al., and cite GER over-correction as their motivation.

**HyPoradise oracles** (Chen et al., NeurIPS 2023 Datasets and Benchmarks, arXiv:2309.15701) [V]
- n-best oracle o_nb: "WER of the 'best candidate' in N-best hypotheses list".
- Compositional oracle o_cp: "achievable WER using 'all tokens' in N-best hypotheses list".

**Grammatical error correction (GEC)** edit precision and recall (the M2 scorer, ERRANT) are the conceptual template for "edit precision" [M].

### 1.2 Notation [P]
- For each utterance: reference r, pre-correction hypothesis h0 (OWSM 1-best), post-correction output h1.
- Apply one normalizer N(.) to r, h0 and h1 before anything else.
  - Earnings-21 itself scores with fstalign synonym and normalization transforms [V]. The synonyms "typically affect 0.3%" of disagreements; the normalizations affect "roughly 5.0% of reference tokens".
- Report harm twice: normalized (lexical harm) and raw cased/punctuated (formatting harm). Voice Memory finds that GER "normalizing digits and spelling" causes many of its breaks.
- lev(x, y) = word Levenshtein distance. e0 = lev(h0, r), e1 = lev(h1, r), n = |r|.

### 1.3 Algorithm: three-way alignment pivoted on h0 [P; implemented and tested, C]
```
INPUT  r, h0, h1   (normalized token lists)
1. A_R <- min-edit alignment(h0 -> r);  A_1 <- min-edit alignment(h0 -> h1)   (same deterministic tie-break)
2. Build 2|h0|+1 slots: even slot 2k = gap before h0[k]; odd slot 2k+1 = h0[k].
   Project r and h1 onto the slots:
     matched or substituted target token -> slot of its h0 token
     inserted target token               -> current gap slot
     h0 token with no counterpart        -> empty slot
   S0[s], SR[s], S1[s] = slot contents of h0, r, h1.
3. edited[s] = (S1[s] != S0[s]).
   Bridge: an unedited, empty gap between two edited slots counts as part of the run.
4. Edit regions = maximal runs.
   Extend a run by an adjacent gap slot if that gap holds reference tokens (h0 deletions next to the edit).
   Optional context padding (pad unchanged tokens). Merge overlapping runs.
5. For each region R (h0_R, h1_R, r_R = concatenated slot contents):
     E0_R = lev(h0_R, r_R);  E1_R = lev(h1_R, r_R);  Delta_R = E0_R - E1_R
     M0 = ref positions matched by h0_R under the optimal local alignment; M1 = same for h1_R
     fixed_tok = |M1 - M0|;  broken_tok = |M0 - M1|;  still_wrong_tok = |r_R| - |M0 union M1|
     label = FIX if Delta_R > 0;  BREAK if Delta_R < 0;  NEUTRAL if Delta_R = 0
     flag MIXED if fixed_tok > 0 and broken_tok > 0
6. Utterance label:
     WORSE if e1 > e0;  BETTER if e1 < e0
     SAME-TOUCHED if e1 = e0 and h1 != h0;  UNTOUCHED if h1 == h0
```

**Properties** (asserted in the code)
- (i) e0 = Σ_R E0_R + (errors outside regions), exactly. Restricting an optimal global alignment to a block of slots is locally optimal.
- (ii) e1 <= Σ_R E1_R + (the same outside errors). Hence e0 - e1 >= Σ_R Delta_R.
- Report residual = (e0 - e1) - Σ Delta_R. It is always >= 0 and was 0 in every test case.
- Caveat: with repeated words, alignment ties can move region boundaries. pad=1 makes labels more stable at the cost of coarser regions.

**Worked examples** (actual output of the code) [C]

| case | r | h0 | h1 | region: E0->E1, label | utterance |
|---|---|---|---|---|---|
| normalization break | the bid is valued at sixty six point six million | = r | ... at $66.6 million | "sixty six point six" -> "$66.6": 0->4, BREAK (broken_tok=4) | worse (0->4) |
| entity fixes | we deployed kubernetes at acme corp | we deployed cooper netties at acne corp | = r | "cooper netties" -> "kubernetes": 2->0 FIX; "acne" -> "acme": 1->0 FIX | better (3->0) |
| wrong -> wrong | ask doctor nguyen today | ask doctor when today | ask doctor win today | "when" -> "win": 1->1 NEUTRAL | same-touched |
| fix and break in one edit | call jan kowalski tomorrow | call yan kowalski tomorrow | call jan kowalsky tomorrow | "yan kowalski" -> "jan kowalsky": 1->1 NEUTRAL, MIXED | same-touched; entity wrong before and after |
| inserted entity | thanks everyone | = r | thanks everyone at nvidia | "" -> "at nvidia": 0->2 BREAK | worse; 1 hallucinated entity introduced |
| deletion repaired | jan kowalski said | kowalsky said | = r | "kowalsky" -> "jan kowalski": 2->0 FIX | better |

### 1.4 Harm metrics, pooled over the test set [P]

**Edit level (regions)**
- **Edit precision** EP = N_fix / N_regions.
- **Region-level harmful-edit rate** HER_reg = N_break / N_regions. Also report the neutral share and the MIXED count.
- **Gross gain** G+ = Σ over regions with Delta>0 of Delta_R. **Gross harm** G- = Σ over regions with Delta<0 of |Delta_R|.
- **Harm ratio** HR = G- / G+ (errors introduced per error removed). G+ - G- <= total e0 - e1.

**Token level**
- F = Σ fixed_tok, B = Σ broken_tok, W = Σ still_wrong_tok.
- **HER_tok** (Voice-Memory style) = B / (F + B + W). State that Voice Memory's own denominator could not be checked.
- **Correct-token break rate** CBR = B / C0, where C0 = number of reference tokens matched by h0. This is an opportunity-normalized false-positive rate, comparable across domains with different WER.
- **Error fix rate** EFR = F / (N_ref - C0). This is recall-like.

**Utterance level**
- Touched rate T = mean[h1 != h0]. This equals Udagawa's %EC.
- Made-worse W- = mean[e1 > e0]. Improved W+ = mean[e1 < e0]. Net = W+ - W-.
- Harmful-intervention rate = W- / T = P(worse | touched).
- Dataset level: count the datasets where WER(h1) > WER(h0). This is Voice Memory's "no dataset regresses" criterion.

**Entity level** (per reference mention; see section 2)
- a = right -> right, b = right -> wrong, c = wrong -> right, d = wrong -> wrong.
- Entity fix rate = c / (c+d). Entity break rate = b / (a+b). ΔEM = (c - b) / M.
- Test with McNemar on (b, c).

**Headroom**
- rho_nb = (WER_h0 - WER_h1) / (WER_h0 - WER_o_nb), using the OWSM N-best oracle.
- rho_tool [P]: same formula against a tool oracle, the per-utterance best hypothesis among everything the agent could see (OWSM N-best, Whisper full re-decode, span re-decodes, LM-weight re-decodes). rho_tool > 1 only when the LLM writes tokens found in no tool output.

### 1.5 Reference implementation (stdlib Python)
Blocks A and B were tested on the examples above. Block C (section 5.3) is untested.

```python
import math, random
from collections import Counter

# ---- Block A: alignment and fix/break/neutral regions ----
def lev_align(a, b):
    """Min-edit alignment a->b. ops: ('C'|'S', i, j); ('D', i, None) a[i] unmatched; ('I', None, j) b[j] unmatched.
    Deterministic tie-break on backtrace: diagonal > D > I."""
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1): d[i][0] = i
    for j in range(m + 1): d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i-1][j-1] + (a[i-1] != b[j-1]), d[i-1][j] + 1, d[i][j-1] + 1)
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i-1][j-1] + (a[i-1] != b[j-1]):
            ops.append(('C' if a[i-1] == b[j-1] else 'S', i-1, j-1)); i -= 1; j -= 1
        elif i > 0 and d[i][j] == d[i-1][j] + 1:
            ops.append(('D', i-1, None)); i -= 1
        else:
            ops.append(('I', None, j-1)); j -= 1
    return ops[::-1], d[n][m]

def project(h0, x):
    """Project x onto the 2n+1 slots of h0 (even slot 2k = gap before h0[k]; odd slot 2k+1 = h0[k])."""
    ops, cost = lev_align(h0, x)
    slots, k = [[] for _ in range(2 * len(h0) + 1)], 0
    for op, i, j in ops:
        if op in ('C', 'S'): slots[2*i+1].append(x[j]); k = i + 1
        elif op == 'D': k = i + 1
        else: slots[2*k].append(x[j])
    return slots, cost

def classify_edits(h0, h1, r, pad=0):
    L = 2 * len(h0) + 1
    S0 = [[h0[s // 2]] if s % 2 else [] for s in range(L)]
    S1, _ = project(h0, h1)
    SR, err0 = project(h0, r)
    edited = [S1[s] != S0[s] for s in range(L)]
    inrun = edited[:]                      # bridge empty unedited gaps between edited tokens
    for q in range(2, L - 2, 2):
        if not edited[q] and edited[q-1] and edited[q+1]: inrun[q] = True
    runs, s = [], 0
    while s < L:
        if not inrun[s]: s += 1; continue
        t = s
        while t + 1 < L and inrun[t+1]: t += 1
        lo, hi = s, t
        if lo % 2 == 1 and SR[lo-1]: lo -= 1          # attach adjacent gap holding ref tokens
        if hi % 2 == 1 and SR[hi+1]: hi += 1
        lo, hi = max(0, lo - 2 * pad), min(L - 1, hi + 2 * pad)
        runs.append([lo, hi]); s = t + 1
    merged = []
    for lo, hi in runs:
        if merged and lo <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], hi)
        else: merged.append([lo, hi])
    covered, regions = [False] * L, []
    for lo, hi in merged:
        cat = lambda S: [w for q in range(lo, hi + 1) for w in S[q]]
        h0R, h1R, rR = cat(S0), cat(S1), cat(SR)
        o0, e0 = lev_align(h0R, rR); o1, e1 = lev_align(h1R, rR)
        m0 = {j for op, i, j in o0 if op == 'C'}; m1 = {j for op, i, j in o1 if op == 'C'}
        dlt = e0 - e1
        regions.append(dict(h0=' '.join(h0R), h1=' '.join(h1R), ref=' '.join(rR), e0=e0, e1=e1, delta=dlt,
                            label='fix' if dlt > 0 else 'break' if dlt < 0 else 'neutral',
                            mixed=(len(m1 - m0) > 0 and len(m0 - m1) > 0),
                            fixed_tok=len(m1 - m0), broken_tok=len(m0 - m1)))
        for q in range(lo, hi + 1): covered[q] = True
    out_err = sum(lev_align(S0[q], SR[q])[1] for q in range(L) if not covered[q])
    err1 = lev_align(h1, r)[1]
    assert out_err + sum(x['e0'] for x in regions) == err0       # exact decomposition for h0
    assert err1 <= out_err + sum(x['e1'] for x in regions)       # upper bound for h1
    return dict(regions=regions, err0=err0, err1=err1, n_ref=len(r),
                residual=(err0 - err1) - sum(x['delta'] for x in regions),
                utt=('worse' if err1 > err0 else 'better' if err1 < err0 else
                     ('same-touched' if h1 != h0 else 'untouched')))
# still_wrong_tok for a region = len(rR) - len(m0 | m1);  C0 = count of 'C' ops in lev_align(h0, r)

# ---- Block B: entity, B/U-WER, hallucination and statistics helpers ----
def ref_view(h, r):
    ops, cost = lev_align(r, h)            # r as source: 'D' = deleted ref word, 'I' = inserted hyp word
    status, ins_before, k = [None] * len(r), Counter(), 0
    for op, i, j in ops:
        if op == 'I': ins_before[k] += 1
        else: status[i] = op; k = i + 1
    return status, ins_before, ops

def entity_correct(h, r, spans):          # spans: [(start, end)) token spans of reference entities
    st, ins, _ = ref_view(h, r)
    return [all(st[t] == 'C' for t in range(s, e)) and all(ins[t] == 0 for t in range(s + 1, e))
            for s, e in spans]

def bu_wer(h, r, blist):                  # Le et al. 2021 definition
    _, _, ops = ref_view(h, r)
    nB = sum(w in blist for w in r); eB = eU = 0
    for op, i, j in ops:
        if op in ('S', 'D'):
            if r[i] in blist: eB += 1
            else: eU += 1
        elif op == 'I':
            if h[j] in blist: eB += 1
            else: eU += 1
    return eB / max(nB, 1), eU / max(len(r) - nB, 1)

def occ(seq, phrase):
    n = len(phrase); return sum(seq[i:i + n] == phrase for i in range(len(seq) - n + 1))

def halluc_entities(h0, h1, r, catalog):   # catalog: list of token lists (bias list, retrieved or tagged entities)
    out = sum(occ(h1, c) for c in catalog)
    hall = sum(max(0, occ(h1, c) - occ(r, c)) for c in catalog)
    intro = sum(max(0, occ(h1, c) - max(occ(h0, c), occ(r, c))) for c in catalog)
    return dict(entity_outputs=out, hallucinated=hall, introduced_by_corrector=intro)

def mcnemar_exact(b, c):
    D = b + c
    if D == 0: return 1.0
    return min(1.0, 2 * sum(math.comb(D, i) for i in range(min(b, c) + 1)) / 2 ** D)

def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - hw, c + hw

def paired_bootstrap(units, B=10000, seed=0):
    """units: one tuple per resampling unit (utterance OR meeting/call/speaker): (err_A, err_B, n).
    For WER, err = word errors and n = ref words; for entity EM, err = wrong mentions and n = mentions.
    Returns the 95% percentile CI of rate_B - rate_A (ratio of sums) and P*(A better)."""
    rng, K, ds = random.Random(seed), len(units), []
    for _ in range(B):
        smp = [units[rng.randrange(K)] for _ in range(K)]
        ds.append((sum(u[1] for u in smp) - sum(u[0] for u in smp)) / sum(u[2] for u in smp))
    ds.sort()
    return ds[int(.025 * B)], ds[int(.975 * B) - 1], sum(d > 0 for d in ds) / B
```

Checks [C]:
- For h1 = "call jan kowalsky tomorrow" with the list {jan, kowalski}: B-WER = 0.5, U-WER = 0.
- `halluc_entities` on the "nvidia" example: hallucinated = 1, introduced_by_corrector = 1.

---
## 2. Entity metrics (definitions to paste)

Let M be the set of reference entity mentions (token spans of r). Sources:
- Earnings-21: NER-tagged references, auto-tagged and then manually reviewed [V].
- SLUE-VoxPopuli: NER labels [V].
- AMI: named-entity annotations, as stated in the project plan [M].
- LibriSpeech: rare words in the Le et al. lists, treated as single-token entities [V].

### 2.1 Entity exact-match accuracy (strict) [P]
**EM(h) = (1/|M|) Σ_m 1[ every reference token of m is aligned as a match in lev_align(r, h) AND no hypothesis token is inserted strictly inside m ]**

- Report it overall and per class (PERSON, ORG, PRODUCT, FAC, numbers, and so on).
- Lenient variant from Husain et al. (Interspeech 2026, arXiv:2609.20828) [V]: "Entity recall — fraction of ground-truth named entities correctly present in the transcript, measured via exact string match after case normalisation."
  - Report it for comparability, but it can give credit for an entity that appears elsewhere in the utterance.
  - The gap between strict and lenient scores shows how much credit comes from such misplaced matches.
- KWS-Whisper (arXiv:2309.09552) also reports "entity recall" next to its mixed error rate (MER) [V].

### 2.2 Entity-WER (NE-WER)
**E-WER = (S_E + D_E + I_E) / N_E** [P definition]
- N_E = number of reference tokens inside entity spans.
- S_E and D_E = substitutions and deletions on those tokens.
- I_E = hypothesis insertions strictly inside an entity span. State this convention; the Earnings-21 paper text does not say how insertions are attributed.

How Earnings-21 reports it (Del Rio et al., Interspeech 2021, arXiv:2104.11348) [V]:
- "Entity WER" per NER class in Table 3, computed with fstalign.
- Easiest classes: DATE, ORDINAL, TIME. Hardest: FAC, ORG, PERSON.
- Selected values, by system:

| | Google | Amazon | Microsoft | Speechmatics | Rev Kaldi | Rev ESPnet | Kaldi.org LibriSpeech |
|---|---|---|---|---|---|---|---|
| overall WER (Table 2) | 17.8 | 17.0 | 15.8 | 16.0 | 13.2 | 11.3 | 48.8 |
| Mean Entity WER | 30.4 | 28.8 | 20.7 | 28.8 | 19.6 | 16.6 | 48.9 |
| PERSON | 48.2 | 46.6 | 45.2 | 51.7 | 46.8 | 42.1 | 75.5 |
| ORG | 35.9 | 39.9 | 35.6 | 44.3 | 32.5 | 31.4 | 68.8 |
| DATE | 9.8 | 7.8 | 5.0 | 6.5 | 5.5 | 4.6 | 30.8 |

- Earnings-21 therefore reports entity error *rates* by class, not exact-match accuracy.
- The text does not say how the "Mean Entity" row is aggregated.
- The corpus has 44 recordings (Table 1: 7+21+5+6+5), about 39 h 16 min [V].

### 2.3 B-WER and U-WER (Le et al., Interspeech 2021, arXiv:2104.02194) [V]
Quote: "(1) WER: overall WER measured on all words, (2) U-WER: unbiased WER measured on words NOT IN the biasing list, and (3) B-WER: biased WER measured on words IN the biasing list. Insertion errors are counted toward B-WER if the inserted word is in the biasing list and U-WER otherwise." "The goal of contextualization is to improve B-WER without degrading U-WER significantly."

Formulas:
- **B-WER = (S_B + D_B + I_B) / N_B** and **U-WER = (S_U + D_U + I_U) / N_U**.
- The reference word's list membership decides whether a substitution or deletion counts toward B or U. The inserted word's membership decides insertions.

LibriSpeech lists [V]:
- Each utterance's list contains all reference words outside the 5,000 most common training words (which cover 90% of occurrences).
- Plus N in {100, 500, 1000, 2000} distractors sampled from 209.2K rare training-vocabulary words.
- Coverage: 5.8K of 52.6K words in test-clean, 5.3K of 52.3K in test-other (10.6% in total).

Caveat [P]: if a NON-list reference word is substituted by a list word (false biasing), that error counts only in U-WER. Always report U-WER and the hallucinated-entity rate next to B-WER.

### 2.4 Keyword precision, recall and F1 (Jung et al., "Spell my name", arXiv:2110.02791) [V]
- TP = keywords inside a matching block between ground truth and ASR output (python difflib).
- FP = keywords in the ASR result outside any matching block.
- FN = keywords in the ground truth outside any matching block.
- P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2PR/(P+R). Their goal is "increasing recall while minimizing reduction in precision".
- Recommendation [P]: compute TP and FN with the same Levenshtein alignment used for EM, because difflib blocks are not minimum-edit alignments.

### 2.5 Hallucinated-entity rate [P, adapted from Nan et al. 2021, V]
Nan et al. (EACL 2021, arXiv:2102.09130) define **prec_s = N(h ∩ s) / N(h)**:
- The share of named entities in the generated text that can be found in the source.
- A low prec_s means severe hallucination.
- A multiword entity matches if any of its n-grams is found.

ASR version. Let catalog C = bias list ∪ retrieved entities ∪ NER-tagged entities in h1, and occ_x(c) = occurrences of c in x.
- **HallER(h) = Σ_c max(0, occ_h(c) - occ_r(c)) / Σ_c occ_h(c)**, and EntPrec = 1 - HallER.
- **Corrector-introduced hallucinations HI = Σ_u Σ_c max(0, occ_h1(c) - max(occ_h0(c), occ_r(c)))**. Report per 100 utterances and per 100 applied entity edits.
- LibriSpeech distractor-injection rate = fraction of utterances where h1 contains a list word that is absent from r and absent from h0.

### 2.6 SLUE-VoxPopuli NER (Shon et al., arXiv:2111.10367) [V]
- Micro-averaged **F1** over the unordered list of (entity phrase, tag) pairs per sentence.
- **label-F1** over tag predictions only.
- For a downstream view, run the same NER tagger on h0 and h1 and report ΔF1 and Δlabel-F1.

### 2.7 ConEC (Huang et al., LREC-COLING 2024) [V, via the Semantic Scholar abstract]
- Builds contextual-ASR benchmarks from earnings calls, using real context material: slides, earnings news releases, and participant names and affiliations.
- "real contexts are noisier than artificially synthesized contexts that contain the ground truth".
- Use it to build realistic bias lists. The metrics it reports were not checked [M].

---
## 3. Statistical testing

### 3.1 Why resample clusters, not utterances
- **Bisani & Ney** (ICASSP 2004, DOI 10.1109/ICASSP.2004.1326009) [V that it exists] introduced bootstrap confidence intervals for ASR. The "probability of improvement" statistic is usually attributed to them [M].
- **Liu & Peng** (blockwise bootstrap, arXiv:1912.09508) [V] split utterances into non-overlapping blocks "(e.g. by speakers)" and resample whole blocks.
  - On AMI dev+eval (25,741 utterances, 189,590 words, 135 blocks), the standard error of ΔWER is 0.067% with the ordinary bootstrap and 0.153% with the blockwise one.
  - The 95% CI widens from (-1.94%, -1.67%) to (-2.09%, -1.51%).
  - In their words, blockwise CIs are "around 1.5 times wider on Conversation data and 2 times wider on AMI Meeting data".
  - In simulation with block size 30, ordinary-bootstrap CIs covered the truth only 78.1% of the time at within-block correlation rho=0.05, 54.4% at rho=0.2 and 41.2% at rho=0.4. Blockwise CIs covered it 94.7-95.9% of the time.
- **Our simulation** [C]: the accuracy difference with meeting-level variation (h0 accuracy ~ Beta(7,3), fix probability ~ Beta(3,7), break probability ~ Beta(0.6,19.4) per meeting):

| design | true 95% half-width | bootstrap over mentions | cluster bootstrap |
|---|---|---|---|
| 16 meetings x 30 mentions | ±4.2 pts | ±2.9 (too narrow) | ±4.1 |
| 44 calls x 12 mentions | ±3.5 pts | ±2.8 | ±3.3 |

### 3.2 Recommended procedure [P]
1. **Pre-register the endpoints.**
   - Primary: ΔEM (agent minus the best budget-matched baseline) on pooled Earnings-21 + AMI entity mentions.
   - Co-primary safety endpoint: made-worse fraction W- (or ΔU-WER), with a non-inferiority margin relative to one-shot GER.
2. **Choose clusters.** Meeting for AMI, call for Earnings-21 (44), speaker for LibriSpeech and SLUE-VoxPopuli. When pooling datasets, resample clusters within each dataset (stratified).
3. **Run a paired cluster bootstrap with B = 10,000.**
   - Draw clusters with replacement and use the same draws for every system.
   - Compute each statistic as a ratio of sums (Σ error difference / Σ n, or Σ(c-b) / ΣM).
   - Report the 95% percentile CI and P*(Δ>0).
4. **Secondary tests.**
   - Exact McNemar on entity mentions.
   - MAPSSWE via SCTK (`sc_stats -t mapsswe`) for WER.
   - A sign test across clusters.
   - Holm-Bonferroni across the roughly 6 baselines.
5. **Report** the number of mentions, number of clusters, b, c, the CIs and effect sizes, not only p-values. Background references, all confirmed to exist [V]: Dror et al., ACL 2018, "Hitchhiker's Guide to Testing Statistical Significance in NLP"; Koehn, EMNLP 2004, paired bootstrap; Card et al., EMNLP 2020, "With Little Power Comes Great Responsibility".

### 3.3 Formulas
- **McNemar** (1947, Psychometrika, DOI 10.1007/BF02295996) [V that it exists].
  - Exact two-sided p = min(1, 2 Σ_{i=0..min(b,c)} C(b+c, i) / 2^(b+c)).
  - Examples [C]: b=15, c=5 gives p = 0.041; b=14, c=6 gives p = 0.115.
  - Asymptotic form: χ² = (|b-c| - 1)² / (b+c) [M].
- **Paired ΔEM standard error** = sqrt(b + c - (b-c)²/M) / M ≈ sqrt(d/M), where d = (b+c)/M is the discordant fraction.
- **MAPSSWE** (Gillick & Cox, ICASSP 1989, DOI 10.1109/ICASSP.1989.266481 [V that it exists]).
  - Implemented in NIST SCTK sc_stats: `-t [ mcn | mapsswe | sign | wilc | anovar | std4 ]` gives McNemar, Matched Pairs Sentence Segment Word Error, sign, Wilcoxon signed-rank and ANOVA [V].
  - Statistic [M]: segments are bounded by words both systems get right; Z_i = N_A(i) - N_B(i); W = mean(Z) / (sd(Z)/sqrt(n_seg)), approximately N(0,1) under H0.
  - It assumes independent segments, so use it only as a cross-check.
- **Wilson CI**: (p + z²/2n ± z sqrt(p(1-p)/n + z²/4n²)) / (1 + z²/n).
- **Design effect** [M, standard survey statistics]: DEFF = 1 + (m̄ - 1)·ICC, and CI half-widths scale by sqrt(DEFF). Liu & Peng's 1.5-2x widening corresponds to DEFF ≈ 2.25-4.

### 3.4 CI widths for small n [C]

(a) Single entity accuracy: Wilson 95% half-width, in points

| mentions n | p=0.5 | p=0.7 | p=0.9 |
|---|---|---|---|
| 100 | ±9.6 | ±8.8 | ±6.0 |
| 200 | ±6.9 | ±6.3 | ±4.2 |
| 500 | ±4.4 | ±4.0 | ±2.6 |
| 1000 | ±3.1 | ±2.8 | ±1.9 |

(b) Paired ΔEM: 95% half-width ≈ 1.96 sqrt(d/n), where d is the discordant fraction (≈ fix rate + break rate on mentions)

| n | d=0.05 | d=0.10 | d=0.20 |
|---|---|---|---|
| 100 | ±4.4 | ±6.2 | ±8.8 |
| 200 | ±3.1 | ±4.4 | ±6.2 |
| 500 | ±2.0 | ±2.8 | ±3.9 |
| 1000 | ±1.4 | ±2.0 | ±2.8 |

(c) Exact McNemar: smallest net gain (b-c)/n, in points, that reaches p < 0.05

| n | d=0.05 | d=0.10 | d=0.20 |
|---|---|---|---|
| 100 | impossible (D=5) | 8.0 | 10.0 |
| 200 | 4.0 | 5.0 | 7.0 |
| 500 | 2.2 | 3.2 | 4.4 |
| 1000 | 1.6 | 2.2 | 3.0 |

(d) Harm rates measured on few edits: HER = 0.3 is ±12.3 points with 50 edits and ±6.3 points with 200 edits (Wilson).

**Take-away:** with about 500 mentions and 10% discordance, only ΔEM of roughly 3 points or more is detectable. At 100 mentions you need 8-10 points. Pool the datasets for the primary test and treat per-dataset results as descriptive.

### 3.5 Few clusters [C]
- With K = 16 clusters, a two-sided sign test needs at least 13 of 16 clusters to favour the agent (p = 0.021); 12 of 16 gives p = 0.077.
- With K = 44 Earnings-21 calls, you need about 30 of 44 (normal approximation; 29 is borderline).
- Percentile cluster-bootstrap CIs become unstable below roughly 20-30 clusters. Add the sign test and a leave-one-cluster-out range as robustness checks [P].

---
## 4. Equal-compute comparisons

### 4.1 How recent papers match compute [V]

| paper | cost unit | how they match |
|---|---|---|
| Snell et al. 2024 (arXiv:2408.03314) | number of generations; FLOPs, with X = 6N·D_pretrain and Y = 2N·D_inference | "FLOPs-matched comparison between a smaller model with additional test-time compute and pretraining a 14x larger model"; scaling parameters by M gives M(X+Y) |
| Brown et al. 2024, "Large Language Monkeys" (arXiv:2407.21787) | samples; inference FLOPs including attention | FLOPsPerToken(ctx) ≈ 2(NumParameters + 2·NumLayers·TokenDim·ctx); Total = Σ_{t≤prompt} FLOPsPerToken(t) + Σ_{t≤decode} FLOPsPerToken(t+prompt)·NumCompletions |
| Wu et al. 2024, "Inference Scaling Laws" (arXiv:2408.00724) | FLOPs(N,T;S) | (N_opt, T_opt; S) = argmin E(N,T;S) subject to FLOPs(N,T,S) = C |
| Wang et al. 2024, "Reasoning in Token Economies" (arXiv:2406.06461) | number of queries and total tokens | "a proposed reasoning strategy should be considered effective only if its performance is better compared to a baseline of equivalent budget"; cap of 20 queries or 10k tokens per question |
| Kapoor et al. 2024, "AI Agents That Matter" (arXiv:2407.01502) | dollar cost | "AI agent evaluations must be cost-controlled"; Pareto curves; 5 runs per agent |
| HAL (Kapoor et al. 2025, arXiv:2510.11977) | dollar cost and tokens, logged automatically | cost-controlled leaderboard; 21,730 rollouts, 9 benchmarks, 9 models, about $40,000 |

Key results behind those rows:
- **Snell**: test-time compute beats the 14x larger model where the small model already has non-trivial success rates.
- **Brown**: at a fixed FLOP budget, Llama-3-8B-Instruct "always obtains higher coverage than the larger (and more expensive) 70B model" on MiniF2F, GSM8K and MATH.
- **Wang**: chain-of-thought self-consistency beat multi-agent debate and Reflexion at equal budget.
- **Kapoor**: simple baselines (retry, warming, escalation) gave Pareto improvements over state-of-the-art agents on HumanEval. They argue for "dollar costs, rather than proxies for cost such as the number of model parameters".

Related sampling-and-voting baselines, all confirmed to exist [V]: self-consistency (Wang et al., ICLR 2023, arXiv:2203.11171), More Agents (Li et al., TMLR, arXiv:2402.05120), and Chen et al. 2024 (arXiv:2403.02419; content not read).

None of these papers uses wall-clock time as the primary axis. For ASR, latency matters, so report it separately.

### 4.2 Cost accounting for this project [P]
Per utterance, log every LLM call (prompt, cached-prefix and generated tokens), every tool call (type, audio seconds, GPU time), and end-to-end wall-clock time. Then derive:

- **C_GPU (primary):** GPU-seconds per utterance.
  - Measure with synchronized timers on one fixed GPU type, batch size 1, fixed precision (bf16) and a fixed serving stack (e.g. vLLM for the LLM; ESPnet or HF for OWSM and Whisper).
  - Exclude model loading.
  - Report both the increment over the shared OWSM first pass and the total.
- **C_FLOP (secondary, hardware-independent):**
  - LLM: Brown et al.'s formula, taking NumParameters, NumLayers and TokenDim from the model's config.json; subtract cached prefix tokens.
  - ASR tools: ≈ 2·N_enc·(encoder frames) + 2·N_dec·(decoded tokens × beam), an approximation.
  - Whisper encodes fixed 30-second windows [M], so re-decoding a cropped span may cost almost as much as a full re-decode. Measure it.
- **C_tok and C_calls (tertiary):** LLM tokens and number of tool calls, as in Wang et al. On their own they are insufficient, because audio tools are not measured in tokens.
- **Latency:** p50 and p95 per-utterance wall-clock time. Sequential agent loops and batchable K samples differ greatly in latency at equal FLOPs.
- **Dollar proxy** (Kapoor): C_GPU × hourly GPU price.

### 4.3 Baselines and compute knobs [P]

| family | knob swept | cost driver |
|---|---|---|
| no correction | — | 0 incremental |
| one-shot GER (HyPoradise style) | N-best size N in {1, 5, 10, 20} | OWSM beam + prompt length |
| GER with K samples (self-consistency / best-of-K) | K in {1, 2, 4, 8, 16}; selector = utterance majority, token-level voting (ROVER style [M]) or CTC-score reranking | K × decoding (+ CTC scoring) |
| bigger LLM, one-shot | Qwen2.5 14B / 32B / 72B Instruct [M sizes] | proportional to parameter count |
| Voice-Memory-style text corrector with abstention | memory on/off, few-shot | prompt length |
| Whisper large-v3 alone; ROVER(OWSM, Whisper) | — | one Whisper pass |
| OWLS 9B | — | one pass of a larger ASR model |
| fixed cascade (every tool) | — | maximum |
| agent | maximum tool calls T_max in {1, 2, 4, 8}; abstention threshold tau | variable |

Brown et al.'s "coverage" means at least one of K samples is correct; it is not accuracy. In ASR correction there is no reference at test time, so a best-of-K baseline needs a selector (vote, CTC score or LLM judge), and the selector's cost counts.

### 4.4 Protocol [P]
1. Freeze hardware and software, warm up, use batch size 1, and run 3-5 seeds for stochastic configs (Kapoor uses 5 runs).
2. For each config on dev and test, measure mean cost c and metrics y (EM, W-, WER), with cluster-bootstrap CIs.
3. **Budget-matched accuracy.**
   - For each baseline family F with points (c_k, y_k), take the running maximum of y over cost (a cheaper, better config can always be chosen instead).
   - Interpolate linearly in log c at the agent's cost c*. Do not extrapolate; if c* is outside the range, run a larger or smaller knob value.
   - Δ_matched = y_agent - max over F of ŷ_F(c*).
   - CI: resample clusters, recompute every point and the interpolation in each replicate.
4. **Decision rule** (following Wang et al.).
   - The agent wins only if Δ_matched > 0 with a CI that excludes 0.
   - Otherwise report "cost-to-match": the cost at which the best baseline reaches the agent's accuracy.
   - Also report the agent's cost to reach the best baseline's accuracy.
5. Repeat the plot with W- on the y-axis. Sampling-based GER can gain EM while also increasing harm.

### 4.5 Presentation [P]
- **Pareto plot**
  - Axes: x = GPU-seconds per utterance (log scale), y = EM; a second panel shows W- or HER_reg.
  - Draw each baseline family as a line through its knob values and the agent as a line over T_max and tau.
  - Error bars: 95% cluster-bootstrap CIs, plus the seed standard deviation.
  - Draw the frontier as a step line. Kapoor's definition: a system is on the frontier if "there is no other agent that has significantly better performance on both dimensions simultaneously".
- **Table:** GPU-seconds, TFLOPs, tokens, tool calls, p50/p95 latency and every metric for each point.
- Code for the frontier and the interpolation is in section 5.3.

---
## 5. Selective prediction and abstention

### 5.1 Definitions [V]
- **Geifman & El-Yaniv** (NeurIPS 2017, arXiv:1705.08500).
  - A selective classifier is a pair (f, g).
  - Coverage φ(f,g) = E_P[g(x)], "the probability mass of the non-rejected region".
  - Selective risk R(f,g) = E_P[loss(f(x), y)·g(x)] / φ(f,g).
  - "The entire performance profile ... can be specified by its risk-coverage curve."
- **Geifman, Uziel & El-Yaniv** (ICLR 2019, arXiv:1805.08206).
  - g_θ(x) = 1[κ(x) > θ].
  - AURC(κ, f | V_n) = (1/n) Σ_{θ∈Θ} r̂(f, g_θ | V_n).
  - The optimal-in-hindsight score κ* ranks every error below every correct prediction: AURC(κ*) = (1/n) Σ_{i=1..r̂n} i / (n(1-r̂) + i) ≈ r̂ + (1-r̂) ln(1-r̂).
  - E-AURC = AURC(κ) - AURC(κ*), unitless and in [0, 1]. Their CIFAR-100 example has risk 0.29 at full coverage and AURC(κ*) = 0.04802.
- **Traub et al.** (2024, arXiv:2407.01032).
  - Generalized Risk(τ) = (1/N) Σ loss_i·I[g(x_i) >= τ], "the joint probability of misclassification and acceptance".
  - AUGRC = area under the generalized-risk vs coverage curve, proposed to fix AURC's weighting flaws.
- **El-Yaniv & Wiener** (JMLR 2010) [V that it exists] lay the foundations. **Kamath, Jia & Liang** (ACL 2020, arXiv:2006.09462) [V that it exists] use selective-QA metrics such as coverage at a target accuracy [M].

### 5.2 Mapping to correction decisions [P]

**(a) Edit level (preferred for harm)**
- Candidate pool = the edits proposed by the agent run once with abstention disabled (tau = -∞), so the pool is fixed across thresholds.
- Each candidate e gets a confidence κ_e, for example:
  - a length-normalized CTC forced-alignment log-likelihood ratio of the candidate versus the original span,
  - agreement with Whisper,
  - the LLM's own confidence.
- Applying an edit = accepting it.
- Loss: loss_e = 1[label = BREAK] makes risk = HER among applied edits; loss_e = 1[label != FIX] makes risk = 1 - EP.
- Coverage = fraction of candidates applied.

**(b) Utterance level with fallback (deployment view)**
- Output h1 if κ_u >= tau, otherwise keep h0.
- Plot WER(φ) (or EM(φ)) against coverage φ. Endpoints: WER(h0) at φ=0 and WER(always act) at φ=1.
- Oracle ordering sorts by Δ_u = e0_u - e1_u; random ordering is the straight line between the endpoints.
- **AUGC = ∫ (WER(h0) - WER(φ)) dφ**.
- **nAUGC = (AUGC - AUGC_rand) / (AUGC_orc - AUGC_rand)**, with AUGC_rand = (WER(h0) - WER(φ=1)) / 2.

**(c) Entity level**
- One decision per proposed entity replacement, with loss = 1[the mention was right in h0 and becomes wrong].

**What to report per system**
- The risk-coverage curve with oracle and random references.
- AURC, E-AURC, AUGRC and HER at 50% coverage.
- Maximum coverage subject to HER <= 5% and <= 10% (coverage at risk).
- The dev-selected operating point tau* with its test HER and coverage.
- CIs from the cluster bootstrap.
- A Voice-Memory-style abstainer with no score gives a single (coverage, risk) point; plot it on the same axes.

### 5.3 Code for section 5 and the Pareto/budget tools (untested; reuses `math` from Block A)
```python
def rc_points(conf, loss):
    """conf: higher = more confident that acting is good; loss in [0,1] per decision (e.g. 1[BREAK]).
    Returns [(coverage, selective_risk, generalized_risk)] at the end of each tie group of conf."""
    n = len(conf); order = sorted(range(n), key=lambda i: -conf[i])
    pts, cum, k = [], 0.0, 0
    while k < n:
        g = k
        while g < n and conf[order[g]] == conf[order[k]]:
            cum += loss[order[g]]; g += 1
        pts.append((g / n, cum / g, cum / n)); k = g
    return pts

def area(pts, col):        # right-Riemann sum over coverage; equals Geifman's (1/n)Σ r̂ for unique confidences
    prev, s = 0.0, 0.0
    for p in pts: s += (p[0] - prev) * p[col]; prev = p[0]
    return s
AURC  = lambda pts: area(pts, 1)
AUGRC = lambda pts: area(pts, 2)

def aurc_optimal(loss):    # Geifman et al. 2019 eq. (3); binary loss
    n, e = len(loss), int(round(sum(loss)))
    return sum(i / (n - e + i) for i in range(1, e + 1)) / n
E_AURC = lambda conf, loss: AURC(rc_points(conf, loss)) - aurc_optimal(loss)

def fallback_curve(conf, e0, e1, nref):
    """Output h1 for the k most confident utterances, h0 elsewhere -> [(coverage, WER)]."""
    n, N = len(conf), sum(nref); order = sorted(range(n), key=lambda i: -conf[i])
    E = sum(e0); pts = [(0.0, E / N)]
    for k, i in enumerate(order, 1):
        E += e1[i] - e0[i]; pts.append((k / n, E / N))
    return pts

def augc(pts):             # area of WER reduction relative to never acting
    w0 = pts[0][1]
    return sum((pts[k][0] - pts[k-1][0]) * (w0 - pts[k][1]) for k in range(1, len(pts)))
# oracle: conf_i = e0[i] - e1[i];  AUGC_rand = (pts[0][1] - pts[-1][1]) / 2
# nAUGC = (augc(agent) - AUGC_rand) / (augc(oracle) - AUGC_rand)

def pareto_front(systems):          # systems: [(name, cost, acc)]
    front, best = [], -float('inf')
    for name, c, y in sorted(systems, key=lambda s: (s[1], -s[2])):
        if y > best: front.append((name, c, y)); best = y
    return front

def acc_at_cost(points, c_star):    # points of ONE baseline family: [(cost, acc)]
    pts, run, out = sorted(points), -float('inf'), []
    for c, y in pts: run = max(run, y); out.append((c, run))      # running max over cost
    if not (out[0][0] <= c_star <= out[-1][0]): return None       # never extrapolate
    for (c0, y0), (c1, y1) in zip(out, out[1:]):
        if c0 <= c_star <= c1:
            w = 0.0 if c1 == c0 else (math.log(c_star) - math.log(c0)) / (math.log(c1) - math.log(c0))
            return y0 + w * (y1 - y0)
    return out[0][1]
```

---
## 6. Verification log

**Checked via arXiv API metadata plus full text (HTML or PDF)**
- Voice Memory 2607.26410
- Udagawa 2407.13300
- HyPoradise 2309.15701
- Le et al. 2104.02194
- Earnings-21 2104.11348
- Jung et al. 2110.02791 (PDF content)
- Husain et al. 2609.20828
- KWS-Whisper 2309.09552
- Yamashita 2505.17410
- SLUE 2111.10367
- Nan et al. 2102.09130
- Liu & Peng 1912.09508
- Snell 2408.03314
- Brown 2407.21787
- Wu 2408.00724
- Wang 2406.06461
- Kapoor 2407.01502
- HAL 2510.11977
- Geifman 2017 1705.08500
- Geifman 2019 1805.08206
- Traub 2407.01032
- SoftCorrect 2212.01039

**Checked via arXiv metadata only (existence and title)**
- Self-consistency 2203.11171
- More Agents 2402.05120
- Chen et al. 2403.02419
- Kamath et al. 2006.09462
- Card et al. 2010.06595
- Ferrer et al. 2412.03700 ("Good practices for evaluation of machine learning systems")
- Koenecke et al. 2402.08021 ("Careless Whisper")
- Frieske & Shi 2401.01572 (ASR hallucinations)
- CopyNE 2305.12839
- Pusateri et al. 2409.06062
- FastCorrect 2105.03842
- GenSEC 2409.09785
- Earnings-22 2203.15591
- TCPGen 2109.00627
- Sun et al. 2306.01942
- KMP biasing 2310.00178
- CTC-assisted contextual ASR 2411.06437
- MaLa-ASR 2406.05839

**Checked via Semantic Scholar**
- Bisani & Ney 2004
- Gillick & Cox 1989
- Koehn 2004
- McNemar 1947
- Dror et al. 2018
- El-Yaniv & Wiener 2010
- ConEC 2024 (abstract)

**Checked via raw GitHub**
- NIST SCTK `doc/st_opt.htm`: sc_stats test options.

**Not verified [M]**
- Bisani & Ney "probability of improvement" naming.
- MAPSSWE formula details.
- Design-effect formula.
- Whisper 30-second windows.
- AMI eval meeting count and LibriSpeech speaker counts.
- Qwen2.5 model sizes.
- Kamath's metric names.
- ROVER.
- M2 / ERRANT.
