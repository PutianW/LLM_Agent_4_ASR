# Voice Memory for Agentic Speech Recognition (Yang et al., NVIDIA, arXiv:2607.26410v1, 29 Jul 2026): implementation details, metrics, data, code, and how to re-implement a fair "Voice Memory without tools" baseline for an OWSM + Qwen2.5-7B agent on AMI or earnings-call data

_Research notes collected 2026-11-11. [V] = checked against the cited source; [U] = not verified._

## Key facts

- The paper exists: arXiv:2607.26410v1, published 2026-07-29, primary category cs.CL (also cs.AI, cs.SD, eess.AS). Authors: Chao-Han Huck Yang, Zih-Ching Chen, Piotr Zelasko, Zhehuai Chen, Jagadeesh Balam, Boris Ginsburg (NVIDIA). arXiv comment: 'Preprint. Technical report and open source: https://huggingface.co/huckiyang/voice-memory'. Only v1 exists. [V]  
  Source: https://export.arxiv.org/api/query?id_list=2607.26410
- Listener-thinker split. The listener is synchronous: a frozen decoder B_phi produces the n-best list H, then a frozen corrector M reads H and the memory s and emits y_hat = M(H, s). The thinker is an asynchronous optimizer that revises s between utterances. The two parts are coupled only through s. The memory is 'a short Markdown document, placed in the corrector's context before each utterance. With s = (empty) this reduces to standard GER.' [V]  
  Source: https://arxiv.org/html/2607.26410 (Sec. 1 Table 1, Sec. 3.2)
- Corrector input is text only: the Whisper (large-v2) 5-best hypotheses plus memory.md. The paper describes no acoustic or confidence scores being passed in. It says Voice Memory 'uses no audio and no training, and runs entirely at inference'. At deployment 'no extra model calls occur' (one LLM call per utterance). [V]  
  Source: https://arxiv.org/html/2607.26410 (Sec. 2, 3.1, 3.2); https://huggingface.co/huckiyang/voice-memory (README data provenance)
- Abstention has no separate token or classifier. The formal policy pi(a|H,s) over {act, abstain} is realized by the corrector's own generation: it is told to output hypothesis 1 unchanged when no rule applies. The released notebook labels a case 'abstain' iff output == nbest[0]. The notebook's real-LLM template is: system = 'You are an ASR corrector. Follow this domain memory strictly:\n' + memory + '\nIf no rule clearly applies, output hypothesis 1 UNCHANGED (abstain).'; user = '5-best ASR hypotheses:\n1. ...\n5. ...\n\nOutput only the corrected transcript.'; the output is .strip().lower(). The paper's own prompt in minimax.py could not be read because that file is gated. [V]  
  Source: https://huckiyang.github.io/voice-memory-notebook/ ; https://raw.githubusercontent.com/huckiyang/voice-memory-notebook/main/voice_memory_demo.ipynb
- Corrector LLMs used. (1) Main study: MiniMax-M3, open weights, about 428B total and 23B active parameters, 1M context. It is both corrector and optimizer. (2) 10-domain breadth study (App. B): Qwen3-30B-A3B as corrector over Whisper-v2-Large n-best. (3) Transfer study: Claude-4.6-Sonnet as a second frozen corrector, and also as optimizer for a self-formed memory, on 50-100 utterances. Semantic gate encoder: all-MiniLM-L6-v2, 4-bit, on-device. [V]  
  Source: https://arxiv.org/html/2607.26410 (Sec. 3.3, Sec. 5, App. B, App. C); https://huggingface.co/MiniMaxAI/MiniMax-M3
- Algorithm 1 (optimizer). Start with s = s* = empty, rejected set R = empty, v* = Score(M, empty, D_sel). For each epoch e and each training batch: run rollouts, split the results into failures F and successes U, propose s' = Op(s, F, U, R, l_e) with at most l_e edits, then compute v' = Score(M, s', D_sel). If v' > v* (strictly), accept s' and set v* = v'. Otherwise add s' to R. Return s*. Edits are 'bounded add/delete/replace edits'. All model calls are forward passes. Train, selection and test splits are disjoint, and test is used once. [V]  
  Source: https://arxiv.org/html/2607.26410 (Sec. 3.2, Algorithm 1)
- Default hyperparameters (App. A): 'We default to 4 epochs, rollout batch 24, selection split 80, and textual learning rate 4 with cosine decay (floor 2), under the "strictly greater" validation gate.' The training split size is not given exactly. Table 2 puts adaptation data at about 10^2 utterances, wall-clock at 'minutes+', 0 parameters and an artifact under 10 KB. [V]  
  Source: https://arxiv.org/html/2607.26410 (App. A, Table 2)
- Gate ablation (Table 7: two seeds, full test). The WER gate maximizes -WER on the selection split. The semantic gate maximizes mean cosine similarity between corrected and reference embeddings. Results: wsj WER gate 4.35 [4.17, 4.54] vs semantic 4.16 [4.08, 4.23]; ls_clean 2.16 [2.08, 2.25] vs 2.12 [2.10, 2.13]. The semantic gate is about 4x more seed-stable on ls_clean. The released code offers gates wer|sem|joint, and sem needs MLX (Apple silicon). [V]  
  Source: https://arxiv.org/html/2607.26410 (Sec. 7.1); https://huggingface.co/huckiyang/voice-memory (README)
- memory.md format: an H1 title followed by short bullet rules, 'typically under 1.5 KB'. Released memory files are 674-2,163 bytes, and the paper says the deployed wsj memory is 776 bytes. Example rules: 'keep the verbatim ASR token; do not normalize.' / 'place 'dollars' after the amount, not '$' before it.' / ATIS (written by Claude): 'RESTRAINT first: keep majority verbatim ASR tokens; edit only a clearly-wrong token.', 'Reconcile the 5 hyps by per-position majority vote', '"usair"/"us air" -> "u s air"', 'Do not invent function words ... or place spellings not seen in the hyps.' [V]  
  Source: https://huckiyang.github.io/voice-memory/ ; https://huggingface.co/huckiyang/voice-memory ; https://huggingface.co/api/models/huckiyang/voice-memory/tree/main?recursive=true
- HER as defined in the paper text (Sec. 3.3): 'We align y_hat against h1 and the reference, then label each token edit as helpful (fixed a wrong token), harmful (broke a correct token), or missed. her is the fraction of all token edits that are harmful.' [V]  
  Source: https://arxiv.org/html/2607.26410 (Sec. 3.3)
- The reported HER values (64% -> 35% on wsj) are not token-level. They are utterance-level. An edited utterance counts as helpful if its WER went down, harmful if it went up, and neutral if it changed with the same WER. Unedited utterances are no_edit. HER = harmful / (harmful + helpful), so neutral and unedited utterances are excluded, and HER is None when there are no such edits. From agwer/edits.py: 'This is the granularity used for the HER values reported in the Voice Memory paper (e.g. 64% -> 35% on wsj)'. A golden test reproduces the paper's own skillopt_asr/harmful_edit.py on a fixed corpus (helpful 1, harmful 2, neutral 1, no_edit 1, HER 0.667). The token-level variant aligns both strings to the reference with RapidFuzz Levenshtein and counts wrong->right as helpful, right->wrong as harmful, and insertion-count changes as edits. [V]  
  Source: https://pypi.org/project/agwer/0.4.11/ (sdist: src/agwer/edits.py, src/agwer/tests/test_paper_reference.py)
- Figure 2 HER, Static GER -> Voice Memory, MiniMax-M3: atis 0.25 -> 0.10, wsj 0.64 -> 0.35, ls_other 0.62 -> 0.43, ls_clean 0.74 -> 0.59. I read these from the PDF's vector bar labels and assigned them to domains by x-coordinate (left bar Static GER, right bar VM). Static GER's HER on ls_clean (0.74) is higher than the 'up to 64%' stated in the abstract. [V]  
  Source: https://arxiv.org/pdf/2607.26410 (page 7, Figure 2)
- Recoverable Information Ratio: rho = (WER_1best - WER_y_hat) / (WER_1best - WER_oracle), where the oracle picks the lowest-WER hypothesis from each n-best list. rho > 1 means the output contains correct tokens that are in no hypothesis. agwer computes corpus-level WERs as a global error ratio and returns None when headroom is 0. Weighted WER (Table 9) is 'a single global error ratio across all datasets'. The paper reports no abstention rate and no fraction of utterances made worse. [V]  
  Source: https://arxiv.org/html/2607.26410 (Eq. 1, Table 9 caption); https://pypi.org/project/agwer/0.4.11/ (agentic.py)
- Data: HyPoradise v0, Whisper large-v2 5-best, ten domains. Test sizes I counted from the HF files: atis 809, wsj_score 836, chime4 1320, cv 2000, coraal 170, lrs2 2259, ls_clean 2620, ls_other 2939, swbd 2000, td3 1155, total 16,108. This matches the paper's '16,108 test samples from 10 datasets'. [V]  
  Source: https://huggingface.co/datasets/PeacefulData/HyPoradise-v0 (test/*.json); https://arxiv.org/html/2607.26410 (App. B)
- Table 3 (MiniMax-M3, semantic-gated VM, full test; columns are 1-best / Oracle / GER0 / GER5 / VM / rho): atis 7.9/4.7/6.3/5.2/4.9/0.96; wsj 4.9/3.6/5.8/4.7/4.3/0.48; chime4 9.9/7.5/9.7/9.4/9.4/0.21; cv 15.4/11.3/13.1/12.7/13.0/0.59; lrs2 11.7/6.7/11.1/10.5/10.9/0.16; coraal 25.6/23.7/25.1/25.9/25.3/0.15; td3 4.1/2.9/4.4/4.3/4.2/-0.09; ls_o 3.7/2.3/4.1/4.0/3.6/0.06; ls_c 1.8/0.8/2.4/2.5/1.9/-0.11. Here VM is worse than the 1-best on td3 and ls_clean. Across nine domains, rho correlates with 1-best WER at r = +0.90. [V]  
  Source: https://arxiv.org/html/2607.26410 (Table 3, Sec. 4)
- Breadth study (Table 9, Qwen3-30B-A3B corrector; columns are raw / VM Combined / +3-shot): weighted 8.36/7.52/7.47; ATIS 8.40/3.40/3.00; CHiME-4 12.69/10.46/10.28; CORAAL 25.83/25.65/25.44; CV 15.44/13.16/13.16; LRS2 11.85/10.69/10.78; LS-Clean 1.79/1.63/1.64; LS-Other 3.67/3.39/3.41; SWBD 15.86/15.47/15.33; TED-3 4.44/4.20/4.05; WSJ 6.03/5.38/5.36. No dataset regresses. 'VM (All Combined) applies negative rules, filtered memory, domain prompts, and oracle gating'. The paper never defines 'oracle gating'. [V]  
  Source: https://arxiv.org/html/2607.26410 (App. B, Table 9)
- Breadth ablation: with no memory (static GER, Qwen3-30B-A3B) weighted WER is 7.66. Negative rules alone bring it to 7.52, which equals the full Combined result. Few-shot examples add another 0.05, reaching 7.47. Most of the gain from raw ASR (8.36) therefore comes from plain GER, and the memory adds about 0.14 absolute. [V]  
  Source: https://arxiv.org/html/2607.26410 (App. B)
- Who writes the memory matters (Sec. 5). Weighted WER by memory: Claude Sonnet 4.6-generated 7.17 (5.4 KB), expert-seeded 7.32 (7.6 KB), expert hand-crafted 7.43, auto-generated 7.52 (9.0 KB). The hand-crafted memory beats the auto-optimized one. [V]  
  Source: https://arxiv.org/html/2607.26410 (Sec. 5, 'Memory provenance')
- Transfer (Table 5: Claude-4.6-Sonnet corrector, 100-utterance test; columns are 1-best / oracle / no memory / +MiniMax memory / +self-formed memory): atis 8.2/4.9/6.7/6.1/3.9 (rho 1.28); wsj 5.3/4.1/6.1/4.6/6.2; ls_other 4.8/3.3/4.3/4.5/4.8; ls_clean 1.9/0.7/1.7/1.8/1.8. [V]  
  Source: https://arxiv.org/html/2607.26410 (Table 5, App. C)
- Robust HyPoradise (Table 4; columns are 1-best / oracle / static / VM / rho), one memory per noise family: CHiME-4 dev-real 7.8/6.3/8.1/7.3/0.31; test-real 9.8/7.8/9.9/9.5/0.17; NOIZEUS 5 dB 14.5/9.2/14.8/12.6/0.36; NOIZEUS 15 dB 2.7/0.9/2.7/2.8/-0.06. VoiceBank-DEMAND and LS-FreeSound are near-null. [V]  
  Source: https://arxiv.org/html/2607.26410 (Table 4, Sec. 6)
- Compute and latency: the paper reports only order-of-magnitude figures (Table 2) and an 'average system latency of 610 ms' for the on-device sentence encoder. It reports no per-utterance corrector latency, no optimizer token cost, and no API spend. The README asks users to keep '--workers 3' for API calls. [V]  
  Source: https://arxiv.org/html/2607.26410 (Table 2, Limitations); https://huggingface.co/huckiyang/voice-memory
- Code and demo reachability. HF repo huckiyang/voice-memory (CC-BY-NC-SA-4.0, gated: auto): the README downloads anonymously, but every code, memory and TSV file (run.py, memory_opt.py, minimax.py, harmful_edit.py, metrics.py, memories/*.md, results.tsv) returns HTTP 401 until the user logs in and accepts the gate. raw.githubusercontent.com/huckiyang/voice-memory/main/README.md returns 404. The notebook source raw.githubusercontent.com/huckiyang/voice-memory-notebook/main (README, index.html, voice_memory_demo.ipynb) returns 200. The demo page https://huckiyang.github.io/voice-memory/ returns 200. agwer 0.4.11 (MIT) is on PyPI. The NemoClaw link is a generic NVIDIA agent-sandbox stack, not Voice Memory code. [V]  
  Source: https://huggingface.co/api/models/huckiyang/voice-memory ; https://raw.githubusercontent.com/huckiyang/voice-memory-notebook/main/README.md ; https://raw.githubusercontent.com/NVIDIA/NemoClaw/main/README.md
- The paper admits text-only limits on named entities. Sec. 7.3: residual errors include 'genuine acoustic confusions (named entities, rare words) that no language prior can resolve... The first bucket is a limit of the cascade rather than of the memory. The information needed to recover the token is simply absent from the n-best list.' App. B: 'out-of-vocabulary proper nouns and British/American spelling variants' cannot be resolved by a text-only corrector 'without the source document'; 42.9% of LS-Clean residual errors fall in these classes. In App. E, VM leaves 'kyster tech'/'mayer' uncorrected, where the reference is 'kaisertech'/'maier'. [V]  
  Source: https://arxiv.org/html/2607.26410 (Sec. 7.3, App. B, App. E)
- The paper is internally inconsistent in places. (a) The abstract says 'up to 64%', but Figure 2 shows 0.74 on ls_clean. (b) The HF README's breadth table gives ls_other VM 4.11 (rho -0.32) and ls_clean 2.09 (rho -0.33), while paper Table 3 gives 3.6 and 1.9. (c) Table 9 raw WERs differ from Table 3 1-best WERs on the same Whisper n-best (WSJ 6.03 vs 4.9, CHiME-4 12.69 vs 9.9). (d) The README attributes the *_claude* memories to 'Claude Opus 4.7 agent loops'; the paper says Claude-4.6-Sonnet. (e) The paper says the deployed wsj memory is 776 bytes, but the released files are 869 and 826 bytes. [V]  
  Source: https://arxiv.org/html/2607.26410 ; https://arxiv.org/pdf/2607.26410 ; https://huggingface.co/huckiyang/voice-memory

## Implications for the plan

- Build the 'Voice Memory without tools' baseline as VM-lite. Use the same frozen Qwen2.5-7B-Instruct as the agent, the same decoding settings (greedy) and the same OWSM evidence. The baseline must not see Whisper hypotheses, bias-list lookups or alignment scores, because those are the agent's tools.
- Start from the notebook prompt template verbatim. Use the identical prompt with an empty memory as the 'static GER0' baseline, so that any VM gain comes only from memory.md. Log abstention as normalized(output) == normalized(h1).
- Keep the parts of Algorithm 1 that make it Voice Memory: empty initial memory; the optimizer LLM proposes at most l_e add/delete/replace edits per step (l: 4 -> 2, cosine); a candidate is accepted only if it strictly beats the best held-out score on a disjoint selection split of about 80 utterances; rejected candidates are fed back; about 4 epochs with rollout batch 24; the test split is used once. These defaults fit a single-GPU budget easily.
- Choose the optimizer deliberately. Using Qwen2.5-7B as both corrector and optimizer is the most faithful setup. The paper shows the memory's author matters (7.17 to 7.52 weighted WER) and that some writer models fail to form memories at all. If time allows, also report a memory written by a stronger optimizer and a hand-written 'expert' memory; the paper's hand-crafted memory (7.43) beat its auto-generated one (7.52).
- Gate on -WER for simplicity; a semantic gate with a standard all-MiniLM-L6-v2 is optional. Do not reproduce 'oracle gating'. It is undefined and may use references at test time.
- Use agwer (pip install agwer, MIT) for every system. Report: WER with the normalizer named; HER at both granularities, labeling the utterance-level one as comparable to the paper; rho against the OWSM n-best oracle (only possible if you produce an n-best); entity F1/recall via agwer.entity_f1 on AMI or earnings entity tokens; abstention rate (no_edit/N); fraction of utterances made worse (harmful/N); word hallucination rate; pooled weighted WER.
- Give every system the same supervision. The agent's prompts and thresholds must be tuned on the same train/selection data VM uses, and neither may touch test. Split AMI by meeting. For Earnings-21, split by call, or take train/selection data from another corpus.
- Isolate the effect of audio. If the agent gets a bias list or ConEC context, also run 'VM-lite + the same bias list as text' so the agent-vs-VM gap measures audio tools, not extra context. Optionally run 'VM-lite + Whisper 1-best as an extra hypothesis, no verification' to separate 'more hypotheses' from 'tool-based verification'.
- Expect small VM-over-GER gains with small open models: 0.14 absolute weighted WER in the paper's Qwen3-30B study. Plan per-utterance bootstrap significance tests, and look for most of the effect in harmful-edit reduction rather than WER.
- Frame the project with the paper's own admission (Sec. 7.3, App. B) that named-entity and rare-word errors absent from the n-best are out of reach for text-only correction. The paper's act/abstain action set is explicitly open-ended, so extending it with tool calls is natural. Show the agent's gains on the named-entity subset, where VM-lite should plateau.
- Confirm with the TA how to get an n-best from OWSM-CTC v4, because rho and the n-best oracle depend on it. Options are CTC prefix beam search over the model's log-probs or an OWSM attention-based model with beam search. With only a 1-best, report WER/HER/entity F1 and drop rho. (Not verified.)
- To see the exact corrector and optimizer prompts (minimax.py, memory_opt.py), one student should log in to Hugging Face and accept the auto-approved gate on huckiyang/voice-memory. I did not accept it on anyone's behalf. Note the repository's non-commercial CC-BY-NC-SA-4.0 license.

## Risks and caveats

- Exact prompts are unverified. The paper's corrector and optimizer prompts (minimax.py, memory_opt.py) sit in a gated HF repo that returns 401 anonymously. The only public prompt is the notebook's illustrative OpenAI-compatible template, which uses a 'gpt-5.2' placeholder model.
- HER definitions differ. The paper text defines HER per token, but the reported 64% -> 35% uses utterance-level accounting with neutral edits excluded (verified from agwer's code and its golden test against the paper's own harmful_edit.py). Comparing your HER to the paper's requires matching the granularity.
- Figure 2 values were recovered from PDF text labels assigned to domains by x-coordinate (left bar = Static GER, right = VM). The legend order and the caption ('VM lowers HER on every domain') support this mapping, but the values were not read from a data table.
- The breadth study's 'VM (Combined)' includes undefined 'oracle gating' and 'domain prompts', and the optimizer for that study is not named. Do not treat Table 9 as a pure Algorithm-1 result, and do not replicate anything that may use references at test time.
- The paper is internally inconsistent in places: the 'up to 64%' vs 0.74 HER on ls_clean, the README vs Table 3 numbers for ls_other/ls_clean, raw WERs differing between Table 3 and Table 9, the Claude model naming, and the 776-byte vs released 869/826-byte wsj memory.
- The paper reports no per-utterance latency, token cost or optimizer cost beyond Table 2's order-of-magnitude figures, so cost comparisons must be measured by the students.
- Results come from Whisper large-v2 5-best lists on HyPoradise. Headroom (rho) and VM gains depend on the ASR front end, so OWSM-CTC outputs, possibly 1-best only, may behave differently. OWSM n-best feasibility is not verified here.
- A 7B corrector/optimizer may be below 'formation competence'; the paper notes MiniMax-M2.7 produced empty memories. An empty memory equals static GER, so plan a fallback such as a stronger optimizer or a hand-written memory.
- Licenses: the HF repo is CC-BY-NC-SA-4.0 and HyPoradise is CC-BY-NC-4.0. Both are non-commercial, which is fine for a course project. agwer is MIT.
- Statements about AMI conventions, Earnings-21 structure and the Whisper normalizer's filler handling come from my background knowledge, not from sources checked in this session.

## Details

## 0. Source and what I checked

- **Paper:** Chao-Han Huck Yang, Zih-Ching Chen, Piotr Zelasko, Zhehuai Chen, Jagadeesh Balam, Boris Ginsburg (NVIDIA), "Voice Memory for Agentic Speech Recognition".
  - arXiv:2607.26410v1, published 2026-07-29, cs.CL (also cs.AI, cs.SD, eess.AS), CC BY 4.0.
  - Only v1 exists. It is a preprint with no venue.
- **Full text:** read from https://arxiv.org/html/2607.26410 (converted with pandoc). The PDF was used only to recover Figure 2's bar labels via `pdftotext -bbox`.
- **Also checked:**
  - HF repo `huckiyang/voice-memory`: README plus API file listing.
  - `agwer` 0.4.11 source from the PyPI sdist (read, not executed).
  - Notebook (`voice-memory-notebook`) and demo page.
  - HyPoradise-v0 test JSONs (text only) to count utterances.
  - MiniMax-M3 model card.

## 1. Architecture: the listener-thinker split

**Formalism (Table 1, Definition 1).**
- An agentic speech system is the tuple (B_phi, M_theta, pi, s, O):
  - B_phi: frozen decoder (ASR).
  - M_theta: frozen LLM corrector.
  - pi(a | H, s): action distribution over A ⊇ {act, abstain}. The superset notation leaves room for more actions.
  - s: persistent external text state, i.e. memory.md.
  - O: the optimizer.
- Output distribution: pi(a|H,s) * p_theta(y_hat | H, s, a).
- Update: s' = Op(s, F, U), asynchronous, accepted only if the score v goes up.
- Objective: "verifiable rewards vs. oracle".
- The paper's three conditions for "agentic":
  - **decision:** act or abstain per utterance;
  - **persistent state:** an inspectable text memory;
  - **self-improvement:** the system revises that state from its own scored outputs.
- Remark 1: "the listener is the synchronous interaction path, the thinker is the asynchronous background path, and the two are coupled only through the persistent artifact text state, s."

**What the frozen corrector receives.**
- H = (h1..hn), the n-best text hypotheses. In all experiments these are the HyPoradise v0 Whisper large-v2 **5-best** lists.
- The memory s, a Markdown document "placed in the corrector's context before each utterance".
- The paper describes no AM/LM scores, confidences, timestamps or audio being passed in. Related Work says VM "learns one accumulated memory, uses no audio and no training, and runs entirely at inference".
- HyPoradise JSON for atis and wsj does contain `am_score`/`score` fields, but nothing indicates they are used.
- "With s = empty this reduces to standard GER."

**Output format and abstention.**
- The output is a single transcript, y_hat = M(H, s).
- Abstention is not a separate token or classifier. The corrector is told to return hypothesis 1 unchanged.
- The released notebook classifies the action post hoc: `action = "act" if out != nbest[0] else "abstain"`.
- The paper's own `minimax.py` prompt is in the gated HF repo and was not readable anonymously. The notebook's drop-in real-LLM corrector is the closest public template, verbatim:

```python
def llm_correct(nbest, memory_text, model="gpt-5.2"):
    hyps = "\n".join(f"{i+1}. {h}" for i, h in enumerate(nbest))
    r = client.chat.completions.create(model=model, messages=[
        {"role": "system", "content":
            "You are an ASR corrector. Follow this domain memory strictly:\n"
            + memory_text +
            "\nIf no rule clearly applies, output hypothesis 1 UNCHANGED (abstain)."},
        {"role": "user", "content":
            f"5-best ASR hypotheses:\n{hyps}\n\nOutput only the corrected transcript."},
    ])
    return r.choices[0].message.content.strip().lower()
```

**Corrector and optimizer LLMs.**

| Role | Model | Where |
|---|---|---|
| Corrector and optimizer (main "depth" study) | MiniMax-M3, open weights. Model card: "~428B parameters and ~23B activated parameters", 1M context | Sec. 3.3, Tables 3, 4, 7 |
| Corrector (10-domain "breadth" study) | Qwen3-30B-A3B (about 3B active) over Whisper-v2-Large n-best. The optimizer for this study is not stated | App. B, Table 9 |
| Second corrector, and optimizer for the self-formed memory | Claude-4.6-Sonnet. The HF README instead says the `*_claude*.md` memories came from "Claude Opus 4.7 agent loops" | Table 5, App. C |
| Writer that failed | MiniMax-M2.7. Its `*_M27.md` memories are "intentionally empty — ... below formation competence" | HF README |
| Semantic gate encoder | all-MiniLM-L6-v2, 4-bit, on-device (MLX) | Sec. 3.3 |

## 2. memory.md and the score-gated optimizer

**Contents.**
- An H1 title followed by short imperative bullet rules.
- The rules the loop learns are "mostly suppressive". Verbatim examples:
  - Paper, Sec. 3.2: `keep the verbatim ASR token; do not normalize.` and `place 'dollars' after the amount, not '$' before it.`
  - ATIS memory written by Claude (`memories/memory_atis_claude.md`, rho = 1.28):
```
# ATIS ASR correction memory (restraint-first)
- RESTRAINT first: keep majority verbatim ASR tokens; edit only a clearly-wrong token.
  Over-correction raises WER.
- Reconcile the 5 hyps by per-position majority vote; the truth is usually the most common token.
- Carrier/airport initialisms are spaced letters: "twa" -> "t w a", "usair"/"us air" -> "u s air".
- Split run-on tokens: "showflights" -> "show flights", "sevenpm" -> "seven pm".
- Do not invent function words ("in"/"and"/"the"/"a") or place spellings not seen in the hyps.
```
  - CHiME-4 memory excerpt:
```
- For "u s air operates" (USAir/airline), prefer variants containing "operates"/"primarily"/"east"/"mideast" over "office"/"operations" even if shorter
- Prefer the nbest candidate containing recognizable proper nouns (city, company, person names) over repeated generic phrases
```
- Rule types seen across the examples:
  - restraint / "do not normalize";
  - n-best reconciliation (majority vote);
  - explicit substitutions;
  - formatting conventions;
  - prohibitions on inventing tokens;
  - preferences for hypotheses that contain proper nouns.
- The breadth study's "Combined" VM also mentions "negative rules, filtered memory, domain prompts, and oracle gating". These are not specified further.

**Size.**
- README: "typically under 1.5 KB".
- The released per-domain files range from 674 to 2,163 bytes (HF API listing).
- Paper: "the deployed wsj memory is 776 bytes". The released `memory_wsj_score_sem.md` is 869 bytes and its backup is 826 bytes.
- The memory-provenance comparison cites memories of 5.4 KB (Claude), 7.6 KB (expert-seeded) and 9.0 KB (auto-generated). These are probably multi-domain or a different format; the paper does not say.
- Paper claim: "a sub-10 KB auditable artifact".

**Initialization.**
- Empty: s, s* <- empty.
- The baseline score is the static-GER score on the selection split: v* <- Score(M, empty, D_sel).

**Algorithm 1 (verbatim structure).**
```
Input: frozen M, optimizer Op; splits D_train, D_sel; epochs E; budget {l_e}
s, s* <- empty; R <- empty; v* <- Score(M, empty, D_sel)
for e = 1..E:
  foreach batch H in D_train:
    Y <- {M(h, s)}; F, U <- failures, successes          // rollout
    s' <- Op(s, F, U, R, l_e); v' <- Score(M, s', D_sel)  // <= l_e edits
    if v' > v*: s* <- s <- s'; v* <- v'                   // accept
    else: R <- R U {s'}                                   // reject
return s*
```

**Who proposes edits.**
- The same frozen LLM that corrects (MiniMax-M3), or Claude in the self-formed-memory experiment.
- "A separate optimizer converts scored rollouts into bounded add/delete/replace edits and accepts an edit only when it strictly improves a held-out score."
- The loop is credited to GEPA, Trace2Skill and SkillOpt.

**"Bounded edits".** At most l_e edit operations per proposal.

**Hyperparameters (App. A).** Verbatim: "4 epochs, rollout batch 24, selection split 80, and textual learning rate 4 with cosine decay (floor 2), under the 'strictly greater' validation gate."
- My reading: l_e starts at 4 edits and decays by cosine to 2 across epochs. The exact schedule is in the gated `memory_opt.py`.

**Held-out score.** Score(M, s', D_sel) on the 80-utterance selection split. Two gates:
- WER gate: -WER.
- Semantic gate: mean cosine between corrected and reference embeddings.
- The code also has a `joint` gate.

**Acceptance.** Strictly greater than the best score so far. Rejected candidates go into R and are fed back to the optimizer.

**Training set size.** Not given. Table 2 says about 10^2 utterances. The translation mini-study used "10 rollout + 20 select items" and a 40-utterance test.

**Cost.**
- Table 2 (order of magnitude): forward passes only, wall-clock "minutes+", about 10^2 utterances, 0 parameters, under 10 KB.
- No token counts or dollar cost are reported.
- My estimate per optimizer step: 24 rollout generations + 1 optimizer generation + 80 selection generations, about 105 short LLM calls. With |D_train| = 240 and E = 4, that is about 40 steps, or about 4.2k short generations per domain. That is minutes to tens of minutes with vLLM for a 7B model.

## 3. Metrics

**HER as defined in the paper text (Sec. 3.3).** "We align y_hat against h1 and the reference, then label each token edit as helpful (fixed a wrong token), harmful (broke a correct token), or missed. her is the fraction of all token edits that are harmful."

**HER as actually computed for the reported numbers (agwer 0.4.11, `edits.py`).** The utterance granularity is the default. Its docstring says: "This is the granularity used for the HER values reported in the Voice Memory paper (e.g. 64% -> 35% on wsj)."
```python
edited = onebest != corrected            # strings already normalized
wer_ob, wer_co = pair_wer(ref, onebest), pair_wer(ref, corrected)
category = ("no_edit" if not edited else
            "helpful" if wer_co < wer_ob else
            "harmful" if wer_co > wer_ob else "neutral")
# HER = harmful / (harmful + helpful); None if no consequential edits
```
- So "breaks correct tokens on up to 64% of its edits" really means: of the wsj test utterances that static GER changed **and** whose sentence WER changed, 64% got worse.
- Neutral edits (changed but same WER) and untouched utterances are excluded from the denominator.

**Token granularity in agwer** (`her_granularity="token"`).
- The reference is aligned to both h1 and the corrected output using RapidFuzz Levenshtein opcodes over whitespace tokens (jiwer-equivalent).
- Per reference token:
  - wrong -> right counts as helpful;
  - right -> wrong counts as harmful;
  - wrong -> wrong counts as missed.
- A change in insertion count counts as harmful (more insertions) or helpful (fewer).

**Golden test against the paper's own code** (`skillopt_asr/metrics.py` and `harmful_edit.py`): helpful 1, harmful 2, neutral 1, no_edit 1, giving HER 0.667. agwer's docs say to state which granularity you used.

**Figure 2 HER** (MiniMax-M3; values from the PDF vector labels, matched to domains by x-coordinate):

| Domain | Static GER | Voice Memory |
|---|---|---|
| atis | 0.25 | 0.10 |
| wsj | 0.64 | 0.35 |
| ls_other | 0.62 | 0.43 |
| ls_clean | 0.74 | 0.59 |

The paper does not say whether these are full-test or subset numbers.

**rho (RIR), Eq. 1.**
- rho = (WER_1best - WER_y_hat) / (WER_1best - WER_oracle).
- The oracle is the per-utterance lowest-WER hypothesis in the n-best.
- rho < 0 means the correction made things worse. rho > 1 means it beat the oracle with tokens found in no hypothesis.
- agwer uses corpus-level WERs and returns None if the headroom is about 0.
- agwer also offers a "compositional oracle" (recombining n-best tokens).

**Other quantities.**
- **Weighted WER:** "a single global error ratio across all datasets" (pooled errors / pooled reference words).
- **Semantic analysis (Table 8):** a decoupling slope (semantic vs surface distance) and "benign mass", the share of residual error with semantic distance below 0.15.
- **Not reported:** abstention rate and fraction of utterances made worse. Both can be derived from agwer's categories: no_edit/N and harmful/N.
- **agwer extras:** `entity_f1`, `word_hallucination_rate`, cpWER/tcpWER.
- **Normalization:** agwer's agentic default is `default_normalize` (lowercase, strip punctuation except apostrophes). `EnglishTextNormalizer` (the Whisper normalizer) is optional.

## 4. Data and results

**Data.**
- HyPoradise v0: Whisper large-v2 5-best (HF `PeacefulData/HyPoradise-v0`, CC-BY-NC-4.0).
- Test sizes I counted: atis 809, wsj_score 836, chime4 1320, cv 2000, coraal 170, lrs2 2259, ls_clean 2620, ls_other 2939, swbd 2000, td3 1155. Total 16,108, which matches the paper.
- Robust HyPoradise covers CHiME-4, VoiceBank-DEMAND, LS-FreeSound and NOIZEUS.

**Table 3** (MiniMax-M3, semantic-gated VM, full test splits; GER0 = zero-shot, GER5 = 5-shot):

| Domain | 1-best | Oracle | GER0 | GER5 | VM_sem | rho_VM |
|---|---|---|---|---|---|---|
| atis | 7.9 | 4.7 | 6.3 | 5.2 | 4.9 | 0.96 |
| wsj | 4.9 | 3.6 | 5.8 | 4.7 | 4.3 | 0.48 |
| chime4 | 9.9 | 7.5 | 9.7 | 9.4 | 9.4 | 0.21 |
| cv | 15.4 | 11.3 | 13.1 | 12.7 | 13.0 | 0.59 |
| lrs2 | 11.7 | 6.7 | 11.1 | 10.5 | 10.9 | 0.16 |
| coraal | 25.6 | 23.7 | 25.1 | 25.9 | 25.3 | 0.15 |
| td3 | 4.1 | 2.9 | 4.4 | 4.3 | 4.2 | -0.09 |
| ls_o | 3.7 | 2.3 | 4.1 | 4.0 | 3.6 | 0.06 |
| ls_c | 1.8 | 0.8 | 2.4 | 2.5 | 1.9 | -0.11 |

- rho vs 1-best WER: r = +0.90 across nine domains.

**HF README breadth sweep** (MiniMax-M3, semantic gate, full test; this table includes swbd):

| Domain | 1-best | Oracle | Static GER | VM | rho |
|---|---|---|---|---|---|
| atis | 7.89 | 4.74 | 6.71* | 4.86 | 0.96 |
| wsj_score | 4.90 | 3.60 | 5.76 | 4.28 | 0.48 |
| cv | 15.42 | 11.31 | 13.07 | 13.01 | 0.59 |
| chime4 | 9.85 | 7.48 | 9.68 | 9.36 | 0.21 |
| swbd | 15.61 | 12.34 | 15.25 | 15.04 | 0.17 |
| lrs2 | 11.66 | 6.70 | 11.14 | 10.86 | 0.16 |
| coraal | 25.57 | 23.68 | 25.11 | 25.28 | 0.15 |
| td3 | 4.08 | 2.92 | 4.36 | 4.17 | -0.09 |
| ls_other | 3.67 | 2.27 | 4.13 | 4.11 | -0.32 |
| ls_clean | 1.79 | 0.89 | 2.40 | 2.09 | -0.33 |

- The asterisk is the README's own: the atis static-GER value comes from results.tsv; the breadth-sweep row gives 6.31.
- The README also reports WER-gated memories that beat the 5-best oracle: wsj_score 3.57 (rho 1.03) and atis 4.12 (rho 1.20).

**Table 9** (Qwen3-30B-A3B corrector, Whisper-v2-Large; "VM (Combined)" = negative rules + filtered memory + domain prompts + oracle gating; "Few-shot" adds 3 in-context examples):

| Dataset | Raw | VM | +Few-shot |
|---|---|---|---|
| ATIS | 8.40 | 3.40 | 3.00 |
| CHiME-4 | 12.69 | 10.46 | 10.28 |
| CORAAL | 25.83 | 25.65 | 25.44 |
| CV | 15.44 | 13.16 | 13.16 |
| LRS2 | 11.85 | 10.69 | 10.78 |
| LS-Clean | 1.79 | 1.63 | 1.64 |
| LS-Other | 3.67 | 3.39 | 3.41 |
| SWBD | 15.86 | 15.47 | 15.33 |
| TED-3 | 4.44 | 4.20 | 4.05 |
| WSJ | 6.03 | 5.38 | 5.36 |
| WEIGHTED | 8.36 | 7.52 | 7.47 |

- Ablation: no memory (static GER) = 7.66 weighted; negative rules alone = 7.52; adding few-shot gives 7.47.
- Irreducible floor on LS-Clean: 42.9% of residual errors are OOV proper nouns or spelling variants, giving a "hard floor of 0.749%".

**Table 4** (Robust VM; columns are 1-best / oracle / static / VM / rho):
- CHiME-4:
  - test-real 9.8 / 7.8 / 9.9 / 9.5 / 0.17
  - test-simu 12.7 / 10.3 / 12.5 / 11.7 / 0.39
  - dev-real 7.8 / 6.3 / 8.1 / 7.3 / 0.31
  - dev-simu 9.7 / 7.9 / 9.8 / 8.8 / 0.47
- NOIZEUS:
  - 0 dB 42.9 / 34.9 / 41.5 / 41.4 / 0.19
  - 5 dB 14.5 / 9.2 / 14.8 / 12.6 / 0.36
  - 10 dB 5.0 / 2.1 / 5.2 / 4.9 / 0.05
  - 15 dB 2.7 / 0.9 / 2.7 / 2.8 / -0.06
- VB-DEMAND and LS-FreeSound are near-null (party rho = 0.03). The 1-best numbers match RobustGER within 0.1.

**Table 5** (Claude-4.6-Sonnet corrector, 100-utterance test; columns are 1-best / oracle / no memory / +MiniMax memory / +self-formed memory):
- atis 8.2 / 4.9 / 6.7 / 6.1 / 3.9 (rho 1.28)
- wsj 5.3 / 4.1 / 6.1 / 4.6 / 6.2
- ls_other 4.8 / 3.3 / 4.3 / 4.5 / 4.8
- ls_clean 1.9 / 0.7 / 1.7 / 1.8 / 1.8

**Table 6** (X->En translation correction, BLEU, 40-utterance test; columns are 1-best / oracle / zero-shot / VM / rho):
- de 33.4 / 42.9 / 34.4 / 34.6 / 0.13
- ja 20.5 / 35.2 / 24.1 / 24.5 / 0.27
- zh 25.3 / 28.9 / 25.6 / 26.5 / 0.32
- fr is discussed only in the text: reconciliation alone scores 53.1 and the memory scores 51.1.

**Table 7** (gate ablation, 2 seeds):

| Domain | WER gate | Semantic gate |
|---|---|---|
| wsj | 4.35 [4.17, 4.54] | 4.16 [4.08, 4.23] |
| ls_clean | 2.16 [2.08, 2.25] | 2.12 [2.10, 2.13] |

**Table 8** (columns are WER / decoupling slope / benign mass):
- atis .080 / 0.60 / 66.4%
- wsj .046 / 0.38 / 67.5%
- ls_other .046 / 0.56 / 53.4%
- ls_clean .021 / 0.59 / 65.6%

**Memory provenance** (weighted WER): Claude Sonnet 4.6 memory 7.17 (5.4 KB); expert-seeded 7.32 (7.6 KB); expert hand-crafted 7.43; auto-generated 7.52 (9.0 KB).

## 5. Baselines, ablations, compute

**Arms in the code (README):**
- A = 1-best
- B = n-best oracle
- C = static GER (no memory)
- D = few-shot GER (5-shot in Table 3, 3-shot in Table 9)
- E = Voice Memory

**External comparisons and ablations.**
- RobustGER (fine-tuned with a noise embedding) is used as an external reference. The paper "matches RobustGER-style robustness", but no head-to-head RobustGER WERs appear in the tables.
- Ablations:
  - WER vs semantic gate (Table 7);
  - components of the Qwen "Combined" system (App. B);
  - memory provenance (Sec. 5);
  - cross-corrector transfer (Table 5; App. C mentions a 4x4 transfer matrix that is "roughly neutral", but its numbers are not shown).
- No comparison against FT/LoRA beyond Table 2's order-of-magnitude contrast.

**Compute and latency.**
- No per-utterance latency, token, or cost numbers for the corrector or optimizer.
- The encoder "average system latency of 610 ms" is the only latency figure.
- At deployment there is one corrector call per utterance with the memory in context. Few-shot "pays a token cost per call".

## 6. Code, demo and links

| Link | Status | Notes |
|---|---|---|
| https://huggingface.co/huckiyang/voice-memory | API 200; README 200; all other files 401 (gated: auto) | CC-BY-NC-SA-4.0. Created 2026-07-14, last modified 2026-08-13. Files listed below. |
| https://huckiyang.github.io/voice-memory/ | 200 | Project page: walkthrough, tables, ATIS memory excerpt, case gallery |
| https://huckiyang.github.io/voice-memory-notebook | 200 | Executed notebook. Source at raw.githubusercontent.com/huckiyang/voice-memory-notebook/main/voice_memory_demo.ipynb (200). Uses a 30-line rule engine as a stand-in for the LLM, plus the OpenAI-compatible template above. Only dependency is `agwer`. |
| raw.githubusercontent.com/huckiyang/voice-memory/main/README.md | 404 | No public GitHub repo; the code lives on HF |
| https://pypi.org/project/agwer/ | 200 | v0.4.11 (2026-07-27), MIT, depends on rapidfuzz. Repo github.com/huckiyang/agwer; raw README 200 |
| github.com/NVIDIA-NeMo/Speech, github.com/NVIDIA/NemoClaw | NemoClaw raw README 200 | Generic NVIDIA links. NemoClaw is "an open source reference stack for running supported AI agents more safely inside NVIDIA OpenShell sandboxes", not Voice Memory code |
| https://huggingface.co/MiniMaxAI/MiniMax-M3 | 200 | "~428B parameters and ~23B activated parameters", 1M context |

**Files in the HF repo:**
- Code: `run.py`, `memory_opt.py` (12 KB), `minimax.py` (6.6 KB), `harmful_edit.py`, `metrics.py`, `evaluator.py`, `baseline.py`, `breadth.py`, `semantic.py`, `data.py`, `robust_*.py`.
- Memories: `memories/` (39 files plus 4 backups) and the index file `memory.md`.
- Results and notes: TSVs, `docs/MEMORY_QUALITY.md`, `docs/ROBUST_VM.md`.

**README quickstart:**
```
python baseline.py wsj_score
python run.py --domain wsj_score --memory memories/memory_wsj_score_sem.md --skip_d --workers 3
python memory_opt.py chime4 --gate sem --workers 3
```
- These need `HYPO_ROOT` set and, for runs that call the model, `MINIMAX_API_KEY`.

## 7. Recommended re-implementation: "VM-lite (no tools)" on OWSM + AMI / earnings calls

**Must keep (for a fair, faithful comparison):**
1. **Same frozen corrector** as the agent (Qwen2.5-7B-Instruct), same decoding (greedy), same OWSM base evidence (n-best if your agent sees an n-best; otherwise 1-best).
   - VM-lite must not get Whisper outputs, alignment scores, or bias lists unless the agent's comparison row gives the same text to both.
2. **Memory is the only learned object.** Start empty. Static GER0 uses the identical prompt with an empty memory.
3. **Bounded edits plus a strict held-out gate:**
   - the optimizer proposes at most l_e add/delete/replace edits;
   - accept only if the selection score is strictly higher than the best so far;
   - keep the rejected history R in the optimizer prompt;
   - train, selection and test are disjoint, and test is touched once.
4. **Abstention = keep h1 verbatim.** Measure it as normalized(output) == normalized(h1).
5. **Same metric code and normalizer for every system** (agwer). Report HER at utterance granularity (paper-comparable) and at token granularity.
6. **Equal labeled-data budget.** Whatever dev data tunes the agent's prompts and thresholds (bias lists, abstain thresholds, tool policies) is also VM's train plus selection pool.

**Can simplify:**
- Hyperparameters: E = 2-4 epochs, batch 24, |D_sel| = 80, l: 4 -> 2, |D_train| about 150-300 utterances.
- One memory per corpus (AMI, earnings).
- Gate on -WER. Optionally use a semantic gate with sentence-transformers all-MiniLM-L6-v2 on GPU or CPU; the paper used MLX 4-bit, which is not required.
- Skip the transfer, translation, noise-family and benign-mass analyses.
- One seed for the main run, plus 2 seeds on one corpus to show variance (the paper's ls_clean WER-gate range is 0.17 absolute).
- Optimizer = the same 7B (most faithful). Optionally add one stronger optimizer, disclosed.
- Optionally add a hand-written "expert" memory row; it is cheap, and the paper shows hand-crafted 7.43 < auto 7.52.

**Do NOT copy:**
- "oracle gating" from the Qwen "Combined" system (undefined; risk of reference leakage);
- any per-test tuning.

**Sketch** (the optimizer prompt and failure definition are my design; the paper's are in the gated code):
```python
def correct(nbest, mem):  # listener; identical prompt for GER0 (mem="")
    sys = ("You are an ASR corrector. Follow this domain memory strictly:\n" + mem +
           "\nIf no rule clearly applies, output hypothesis 1 UNCHANGED (abstain).")
    usr = ("5-best ASR hypotheses:\n" + "\n".join(f"{i+1}. {h}" for i, h in enumerate(nbest)) +
           "\n\nOutput only the corrected transcript.")
    out = qwen(sys, usr, temperature=0).strip().lower()
    return out or nbest[0]

def score(mem, sel):  # gate: higher is better
    return -agwer.wer([u.ref for u in sel], [correct(u.nbest, mem) for u in sel], normalize=NORM)

def optimize(train, sel, E=4, B=24, lmax=4, lmin=2):
    s = best = ""; vbest = score("", sel); R = []
    for e in range(E):
        l = round(lmin + (lmax - lmin) * (1 + cos(pi * e / max(E - 1, 1))) / 2)
        for batch in chunks(shuffle(train), B):
            outs = [correct(u.nbest, s) for u in batch]
            F = [(u, o) for u, o in zip(batch, outs) if wer(u.ref, o) > 0]   # incl. broken-correct cases
            U = [(u, o) for u, o in zip(batch, outs) if wer(u.ref, o) == 0]
            edits = optimizer_llm(memory=s, failures=F, successes=U, rejected=R[-3:], max_edits=l)
            s_new = apply_ops(s, edits[:l])        # JSON ops: add / delete / replace
            v = score(s_new, sel)
            if v > vbest: s = best = s_new; vbest = v   # strict acceptance
            else: R.append(s_new)
    return best
```

**Project-specific notes.**
- OWSM-CTC n-best:
  - rho and the oracle need an n-best. Check with the TA whether to use CTC prefix beam search over OWSM-CTC v4 log-probs, or an attention-based OWSM with beam search. (Not verified here.)
  - With only a 1-best, VM-lite still works: the prompt becomes "ASR hypothesis: ...". Report WER/HER/entity F1 and drop rho.
- AMI conventions:
  - AMI references contain fillers and backchannels, which fall in the paper's "annotation artifact" bucket.
  - Pick one normalizer and use it everywhere. A learned memory may chase transcription conventions, so report entity metrics alongside WER.
- Earnings calls:
  - Earnings-21 is a test-style corpus. Split train/selection by call, disjoint from test, and give the agent the same split.
  - If the agent uses ConEC or bias lists, add a "VM-lite + same context as text" row so the agent-minus-VM gap isolates audio tools.
- Metrics to report for every system:
  - WER (normalizer named);
  - entity F1/recall or NE-WER (`agwer.entity_f1` with the entity token set);
  - HER (utterance and token);
  - rho (if n-best);
  - abstention rate = no_edit/N;
  - fraction made worse = harmful/N;
  - word hallucination rate;
  - pooled weighted WER;
  - online cost: LLM calls, tokens and latency per utterance;
  - offline cost: optimizer calls.
- Significance: expected VM-over-GER deltas are small (Qwen3-30B study: 7.66 -> 7.52). Use per-utterance paired bootstrap.

## 8. What the paper says about audio access, tools, verification and limitations

**Text-only by design.**
- "it learns one accumulated memory, uses no audio and no training, and runs entirely at inference."
- It contrasts itself with Speech-Hands and Speech-Mind, whose agency is "acoustic, learned in weights, and re-decided each utterance".
- Conclusion: "the same trust can be trained into weights from audio [54], but Voice Memory acquires it from inference-time feedback".

**Named entities are out of reach (Sec. 7.3).**
- "genuine acoustic confusions (named entities, rare words) that no language prior can resolve ... The first bucket is a limit of the cascade rather than of the memory. The information needed to recover the token is simply absent from the n-best list."

**Irreducible floor (App. B).**
- "out-of-vocabulary proper nouns and British/American spelling variants ... no text-only corrector can resolve without the source document".
- 42.9% of LS-Clean residual errors fall into these classes.

**Translation traces (App. D).** "the optimizer repeatedly identified reference content present in no hypothesis (place names, idioms, legal terms) as unrecoverable and declined to encode guesses."

**Named-entity cases.**
- Intro: "Bentsen" is decoded as "benson".
- App. E (WSJ): VM keeps "kyster tech ... mister mayer", while the reference is "kaisertech ... mister maier".

**Verification exists only in the text domain.** The gate checks memory edits offline against references. There is no per-utterance verification of candidates against audio; the act/abstain decision comes purely from the LLM's own generation.

**Limitations section.**
- A single main corrector.
- rho and benign mass depend on the sentence encoder.
- Mentions "releasing the protocol and audio-visual memory formation [24, 8]".
- README limitation: "rho depends on the n-best list (Whisper large-v2 5-best throughout); a different ASR front end changes the headroom."

**Framing for the project.** A = {act, abstain} is written as a superset, so adding tool-call actions (re-decode a span, CTC-score a candidate, look up a bias list) is a natural extension. Showing gains on named-entity tokens that VM-lite cannot reach directly targets the limitation the paper states.

## 9. Inconsistencies and caveats to keep in mind
- **HER:** the text gives a token-level definition, but the reported numbers use utterance-level accounting with neutral edits excluded.
- **"Up to 64%":** the abstract's figure is wsj; Figure 2 shows 0.74 on ls_clean.
- **"No regression":** the abstract's claim refers to the Qwen3-30B "Combined" system (Table 9). With MiniMax (Table 3), VM is worse than the 1-best on td3 and ls_clean.
- **README vs Table 3:** the README breadth numbers differ from Table 3 for ls_other and ls_clean.
- **1-best WERs:** Table 9 raw WERs differ from Table 3 1-best WERs on the same Whisper n-best, likely due to different normalization or runs.
- **Claude model naming:** the paper says Sonnet 4.6; the README says Opus 4.7.
- **WSJ memory size:** the paper says 776 bytes; the released files are 869 and 826 bytes.
- **Small samples:** the Claude transfer study uses 50-100 utterances, and the translation study 40.
- **Code access:** the HF code is gated, so the exact prompts, failure/success definitions and edit-operation format are unverified.
