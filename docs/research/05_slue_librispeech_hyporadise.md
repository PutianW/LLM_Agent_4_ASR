# Comparison of three evaluation sources for the OWSM + frozen-LLM named-entity correction agent: (A) SLUE-VoxPopuli NER, (B) LibriSpeech rare-word biasing lists from Le et al. 2021, (C) HyPoradise domains

_Research notes collected 2026-11-11. [V] = checked against the cited source; [U] = not verified._

## Key facts

- Sizes of SLUE-VoxPopuli v0.2: fine-tune 5,000 utterances (14.5 h), dev 1,753 (5.0 h), test 1,842 (4.9 h). License CC0, domain European Parliament. Table 1 labels the speech type 'Scripted'. [V]  
  Source: https://arxiv.org/pdf/2111.10367 (Table 1)
- NER phrase counts in SLUE-VoxPopuli by the 7 combined classes (fine-tune/dev/test): PLACE 2012/642/731, QUANT 923/327/246, ORG 864/259/273, WHEN 762/260/186, NORP 647/220/348, PERSON 272/51/81, LAW 250/60/96. Totals: 5,730 / 1,819 / 1,961 mentions, which is about 364 NE mentions/h on dev and 400/h on test. Without QUANT and WHEN (numbers and dates) it is 1,232 on dev (about 246/h) and 1,529 on test (about 312/h). [V]  
  Source: https://arxiv.org/pdf/2111.10367 (Table 2; per-hour rates computed by me)
- Distinct NE phrases in the SLUE-VoxPopuli test set: GPE 120, LOC 34, ORG 126, NORP 91, PERSON 59, LAW 75, DATE 119, CARDINAL 84. Dev: GPE 96, ORG 100, PERSON 44, LAW 41. The 18 OntoNotes raw labels map onto the 7 combined classes. EVENT, FAC, LANGUAGE, PRODUCT and WORK_OF_ART are discarded. [V]  
  Source: https://arxiv.org/pdf/2111.10367 (Appendix Table 8)
- SLUE-VoxPopuli test labels are public. The HF card says '(Jan. 8 2024) Test set labels are released', and the repo contains data/voxpopuli/test.tsv next to test_blind.tsv. The repo is gated='auto' (click-through), so without an HF token the TSVs return HTTP 401 while README.md is readable. HF config 'voxpopuli' has train 5,000, validation 1,753 and test 1,842 rows, with fields normalized_text, raw_text, raw_ner/normalized_ner (18 OntoNotes types) and raw_/normalized_combined_ner (7 types). normalized_combined_ner is the one used in standard evaluation. [V]  
  Source: https://huggingface.co/api/datasets/asapp/slue ; https://huggingface.co/datasets/asapp/slue/resolve/main/README.md
- The ASAPP release zip is still served at https://public-dataset-model-store.awsdev.asapp.com/users/sshon/public/slue/slue-voxpopuli_v0.2_blind.zip (HTTP 200, 398,450,006 bytes, Last-Modified 2022-09-26). It is the 'blind' release that slue-toolkit scripts/download_datasets.sh fetches, so test labels have to come from the HF repo. [V]  
  Source: https://raw.githubusercontent.com/asappresearch/slue-toolkit/main/scripts/download_datasets.sh (plus a HEAD request to the zip URL)
- The asapp/slue-phase-2 config 'vp_nel' is not gated. It has SLUE-VoxPopuli dev (1,750) and test (1,838) utterances with audio, word_timestamps and ne_timestamps (ne_label, char offsets, start_sec, end_sec). These are entity time spans usable for checking the span-cropping tool. [V]  
  Source: https://huggingface.co/datasets/asapp/slue-phase-2/resolve/main/README.md
- SLUE dev and test are the canonical VoxPopuli English dev and test sets. The paper says 'We retain the canonical splits provided in the official repository for the dev and test sets', and facebook/voxpopuli 'en' has exactly validation 1,753 and test 1,842 (train 182,482). The fine-tune set is about 15 h sampled from VoxPopuli train. VoxPopuli is CC0. [V]  
  Source: https://arxiv.org/pdf/2111.10367 ; https://huggingface.co/api/datasets/facebook/voxpopuli
- The OWSM v3 data recipe puts data/VoxPopuli/train in train_sets and data/VoxPopuli/dev in valid_sets. The VoxPopuli test split is prepared by prepare_voxpopuli.sh ('train dev test') but never combined. As a result, SLUE test is unseen by OWSM, SLUE dev was OWSM validation data, and the SLUE fine-tune set is in OWSM training. The same file has AMI ihm_train in training and ihm_dev in validation, LibriSpeech train-960 in training and dev-clean/dev-other in validation, TEDLIUM3/train and CommonVoice/train in training, and WSJ train_si284 in training with test_dev93 in validation. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/egs2/owsm_v1/s2t1/local/data.sh (owsm_v3/s2t1/local/data.sh symlinks to it); https://raw.githubusercontent.com/espnet/espnet/master/egs2/owsm_v3/s2t1/local/prepare_voxpopuli.sh
- OWSM v4 is trained on cleaned YODAS (166k h, 75 languages) 'alongside existing OWSM data'. OWSM-CTC v4 1B is trained for 3 epochs on 320k h of public audio. [V]  
  Source: https://arxiv.org/abs/2506.00338 ; https://huggingface.co/espnet/owsm_ctc_v4_1B
- The fbai-speech is21_deep_bias folder contains README.md, score.py, words/all_words.count.txt, words/common_words_5k.txt (5,000 lines), words/all_rare_words.txt (209,291 lines), ref/test-clean.biasing_{100,500,1000,2000}.tsv and ref/test-other.biasing_{100,500,1000,2000}.tsv (all 8 fetched, HTTP 200), plus hyp/ and results/ folders. No dev lists are released (dev-clean.biasing_100.tsv returns 404). The repo is MIT licensed. [V]  
  Source: https://raw.githubusercontent.com/facebookresearch/fbai-speech/main/is21_deep_bias/README.md ; https://raw.githubusercontent.com/facebookresearch/fbai-speech/main/LICENSE
- Each ref TSV row has 4 tab-separated columns: utterance ID, reference text, a JSON list of the reference's rare words, and a JSON list of biasing words. The biasing list is a superset: the reference rare words plus N distractors, e.g. 100–117 entries for N=100. [V]  
  Source: https://raw.githubusercontent.com/facebookresearch/fbai-speech/main/is21_deep_bias/ref/test-clean.biasing_100.tsv
- Rare-word counts, computed from the TSVs. test-clean: 2,620 utterances, 52,576 words, 5,761 rare-word tokens (10.96%), 4,250 distinct, 1,980 utterances with at least one rare word. test-other: 2,939 utterances, 52,343 words, 5,350 rare tokens (10.22%), 3,838 distinct, 2,141 utterances with at least one. The paper states '5.8K out of 52.6K words in test-clean and 5.3K out of 52.3K words in test-other (i.e., 10.6% total word coverage)'. [V]  
  Source: https://raw.githubusercontent.com/facebookresearch/fbai-speech/main/is21_deep_bias/ref/ ; https://arxiv.org/pdf/2104.02194
- Definitions in Le et al. 2021: rare words are words outside the 5,000 most common words of the audio training set, which cover 90% of occurrences. N in {100, 500, 1000, 2000} distractors are sampled from 209.2K rare words. 'U-WER: unbiased WER measured on words NOT IN the biasing list ... B-WER: biased WER measured on words IN the biasing list. Insertion errors are counted toward B-WER if the inserted word is in the biasing list and U-WER otherwise.' [V]  
  Source: https://arxiv.org/pdf/2104.02194 (Sec. 2.1)
- score.py classifies words using column 3 (the reference rare words), not column 4. It uses sclite-style costs (substitution 4, insertion/deletion 3). An insertion counts toward B-WER only if the inserted word is one of that reference's rare words. Because the reference words are the same for every list size, B-WER changes with N only through the system's own use of the list. [V]  
  Source: https://raw.githubusercontent.com/facebookresearch/fbai-speech/main/is21_deep_bias/score.py
- Published OWSM-family reference numbers on these lists (WER with B-WER in parentheses): OWSM v3.1 base without biasing 3.9 (15.5) on test-clean and 9.5 (32.2) on test-other. OWSM-Biasing base gives 3.0 (3.9) at N=100 and 3.8 (6.9) at N=2000 on test-clean, and 7.9 (11.5) at N=100 and 9.2 (16.7) at N=2000 on test-other. The paper says 'We use the same biasing list as in [33]'. [V]  
  Source: https://arxiv.org/html/2506.09448v1 (Table 2)
- The HF dataset id is PeacefulData/HyPoradise-v0 (MIT, not gated, last modified 2024-03-11). It holds train/*.json|csv and test/test_{atis,chime4,coraal,cv,lrs2,ls_clean,ls_other,swbd,td3,wsj_score}.json. Related repos: PeacefulData/HyPoradise-v1-GigaSpeech, PeacefulData/Robust-HyPoradise, PeacefulData/HyPoradise-pilot. [V]  
  Source: https://huggingface.co/api/datasets?search=hyporadise ; https://huggingface.co/api/datasets/PeacefulData/HyPoradise-v0
- HyPoradise domains with train/test pairs: LibriSpeech (audiobooks) train-960 88,200 / test-clean 2,620 + test-other 2,939; CHiME-4 (noise) 8,738 / test-real 1,320; WSJ (business news) train-si284 37,514 / dev93 503 + eval92 333; SwitchBoard (telephone) 36,539 / eval2000 2,000; CommonVoice 5.1 (accented English) 49,758 / 2,000; TED-LIUM 3 (TED talks) 47,500 / 2,500; LRS2 (BBC audio) 42,940 / 2,259; ATIS (airline info) 3,964 / 809; CORAAL (interview) 1,728 / 100. Totals: 316,881 train and 17,383 test (more than 334K overall). [V]  
  Source: https://arxiv.org/pdf/2309.15701 (Table 1, Sec. 3.2)
- N-best generation: WavLM-large front-end + ESPnet Conformer fine-tuned on LS-960 with Transformer LM rescoring, and Whisper-Large (the appendix says Whisper-LargeV2). Beam 60, top-5 kept after removing duplicates. The HF LibriSpeech test files are WavLM output: I measured 1-best WER 1.79% on test-clean and 3.67% on test-other, matching the paper's '1.8% by WavLM'. The other domains' 1-best WERs roughly match the Whisper baselines in the paper's Table 2, except TD3. [V]  
  Source: https://arxiv.org/pdf/2309.15701 ; https://huggingface.co/datasets/PeacefulData/HyPoradise-v0/tree/main/test
- Only test_atis.json has an utterance 'id' field (e.g. 'i09067ss'). The other test files have only input (5-best), output (reference), input1/input2/instruction/score, so nothing maps directly back to audio. For LibriSpeech, exact matching of reference text against the fbai ref TSVs recovers the IDs: 2,618 of 2,620 test-clean and 2,937 of 2,939 test-other items are unique matches. The remaining 2+2 items share a duplicated transcript, and 0 items fail to match. [V]  
  Source: https://huggingface.co/datasets/PeacefulData/HyPoradise-v0/tree/main/test (my join script against fbai ref TSVs)
- The HF test files disagree with the paper on two sizes: test_td3.json has 1,155 items (paper says 2,500) and test_coraal.json has 170 (paper says 100). The others match: 809, 1,320, 2,000, 2,259, 2,620, 2,939, 2,000, 836. [V]  
  Source: https://huggingface.co/datasets/PeacefulData/HyPoradise-v0/tree/main/test
- Three HyPoradise test sets are carved out of source TRAIN splits: CommonVoice ('randomly select 51,758 samples from its train-en split ... test set contains 2,000'), TED-LIUM 3 ('randomly select 50,000 samples from its train split') and LRS2. OWSM trains on CommonVoice/train and TEDLIUM3/train, so the HP CV and TD3 test items are probably in OWSM training. HP WSJ dev93 is OWSM's validation set (test_dev93). [V]  
  Source: https://arxiv.org/pdf/2309.15701 (Sec. 3.2) + https://raw.githubusercontent.com/espnet/espnet/master/egs2/owsm_v1/s2t1/local/data.sh
- LibriSpeech audio is CC BY 4.0 and not gated on HF (openslr/librispeech_asr). Anonymous HF API calls for mozilla-foundation/common_voice_5_1 and LIUM/tedlium return 401, so CV 5.1 and TED-LIUM 3 are no longer one-click downloads from HF. [V]  
  Source: https://huggingface.co/api/datasets/openslr/librispeech_asr ; https://huggingface.co/api/datasets/mozilla-foundation/common_voice_5_1 ; https://huggingface.co/api/datasets/LIUM/tedlium
- Licensing of the other HP source corpora. Free: CommonVoice (CC0), TED-LIUM 3 (OpenSLR SLR51, CC BY-NC-ND 3.0), CORAAL (free download from the Univ. of Oregon; HF mirrors tag it cc-by-nc-sa-4.0). Licensed: WSJ (LDC93S6A/LDC94S13A), Switchboard + eval2000 (LDC97S62; LDC2002S09/T43), CHiME-4 (needs a WSJ0 license), ATIS (LDC93S5/LDC94S19/LDC95S26). LRS2 needs a signed BBC R&D agreement (non-commercial). [U]  
  Source: memory; CORAAL tag from https://huggingface.co/api/datasets?search=coraal
- LibriSpeech test-clean is about 5.4 h and test-other about 5.1 h. These durations are used for the per-hour figures: about 1,067 rare-word tokens/h on test-clean and 1,049/h on test-other. [U]  
  Source: Panayotov et al. 2015 (memory; not fetched)
- I scored HyPoradise's WavLM 1-best with B-WER/U-WER against the fbai lists (unit-cost alignment). test-clean: WER 1.79, U-WER 1.01, B-WER 8.19, with 472 rare-word substitutions+deletions; 192 of them (41%) have the correct word somewhere in hypotheses 2–5. test-other: WER 3.67, U-WER 2.09, B-WER 17.55, with 939 rare-word errors, 277 (29%) recoverable from the N-best. [V]  
  Source: computed from https://huggingface.co/datasets/PeacefulData/HyPoradise-v0 test_ls_*.json + https://raw.githubusercontent.com/facebookresearch/fbai-speech/main/is21_deep_bias/ref/

## Implications for the plan

- Requirement (i), a HyPoradise domain with audio and little licensing work: use LibriSpeech test-clean + test-other, the HP 'Audiobooks' domain, and score with the Le et al. biasing lists (WER, U-WER, B-WER). The audio is CC BY 4.0 and ungated, the lists are MIT, and OWSM never trained on these test sets. HP N-best items map back to LS utterance IDs by exact transcript match (99.9%). There is also a published OWSM-family B-WER reference (OWSM-Biasing, arXiv 2506.09448).
- Requirement (ii), the most named-entity occurrences per hour: use the SLUE-VoxPopuli test set (1,842 utterances, 4.9 h, 1,961 annotated NE mentions, about 400/h; about 312/h without numbers and dates). Test labels have been public since 2024-01-08, and the audio and annotations are CC0. Use SLUE dev (1,819 mentions) only for prompt and threshold tuning: it was OWSM validation data. The fine-tune set must not be used as held-out data because it is in OWSM training.
- Recommended final design: two evaluation sets, LS test-clean/test-other (HP domain, rare-word focus, about 10.5 h) and SLUE-VoxPopuli test (NE focus, 4.9 h). That is about 15 h of test audio, which is feasible to decode with OWSM-CTC v4, Whisper large-v3 and OWLS 9B within 5 weeks.
- For the HP-style one-shot GER baseline: regenerate 5-best lists from your own OWSM model on LS so the inputs match your ASR, using beam search with the encoder-decoder OWSM v4 or a CTC prefix beam. Also run it once on HP's original WavLM 5-best so the number is comparable with the HyPoradise paper. Note that the HP LS N-best come from WavLM, not Whisper.
- Bias-list tool caveat: every Le et al. list contains all the reference's rare words by construction (column 4 is a superset of column 3), so it is partly an oracle. Report N=1000/2000 alongside N=100, and add a 'no list' condition so the agent's gains are not just list lookup. Dev lists are not released: build them for dev-clean/dev-other yourselves with the same recipe (rare = not in common_words_5k.txt, distractors sampled from all_rare_words.txt). dev-clean/dev-other were OWSM validation sets, which is fine for tuning.
- For the SLUE NE metric: score entity-level recovery using normalized_text plus the normalized_combined_ner spans, e.g. NE-phrase recall/accuracy or 'NE-WER' over entity tokens, alongside WER. Optionally add the standard SLUE pipeline NER F1 with a fixed text NER tagger. asapp/slue-phase-2 vp_nel gives entity start/end times, which allow an oracle analysis of the 'crop a low-confidence span and re-decode' tool.
- Text normalisation needs a single policy. SLUE normalized_text is lowercase with spelled-out numbers ('two thousand and twelve'). LibriSpeech is lowercase without punctuation. Whisper and Qwen output must be normalised the same way (e.g. the Whisper EnglishTextNormalizer plus number verbalisation) before computing B-WER or NE metrics.
- Avoid HP CommonVoice, TED-LIUM 3 and LRS2 test items for OWSM: they were carved from the source TRAIN splits, which OWSM trains on (for CV and TED-LIUM 3), have no IDs, and CV/TED-LIUM are no longer on HF anonymously. HP WSJ dev93 is OWSM validation data. If the professor wants a second HP domain, WSJ eval92 (333 utterances, LDC) or CORAAL (only 100–170 utterances, free, non-commercial) are the only reasonable ones.
- Side finding for the AMI-IHM candidate: OWSM v3+ trains on AMI ihm_train and validates on ihm_dev, so only AMI eval is clean for OWSM.
- For downloads: SLUE needs an HF login with the gate accepted (gated=auto), then data/voxpopuli/test.tsv or the parquet. Alternatively, take the audio from facebook/voxpopuli 'en' validation/test (CC0, ungated, same utterance counts) and the labels from the HF TSV. The ASAPP zip (398 MB) is the blind release and has no test labels.

## Risks and caveats

- LibriSpeech 'rare words' are defined by frequency (outside the top 5k training words), not by NE annotation. Many are ordinary words ('cabinet', 'drawers', 'oppressor'). Claims about named entities should rest on SLUE-VoxPopuli, with LibriSpeech presented as 'rare/long-tail words'.
- Each Le et al. biasing list contains every rare word of its reference, so an agent with a list-lookup tool gets partial oracle information. Report several N values and a no-list condition.
- SLUE dev is VoxPopuli dev, which is OWSM's validation set. Tune on it, but report final numbers only on SLUE test. The SLUE fine-tune set is inside OWSM training.
- Whisper's training data is undisclosed and could include LibriVox audiobooks or European Parliament video. OWSM v4's YODAS portion could include European Parliament YouTube content. Neither was verified.
- My B-WER figures for HyPoradise's WavLM 1-best use a unit-cost alignment, not score.py's sclite weights (sub 4, ins/del 3), so expect small differences. Run your own scorer for final numbers rather than executing the downloaded score.py blindly. I did not run it.
- The HF file sizes for HyPoradise TED-LIUM 3 (1,155) and CORAAL (170) disagree with the paper (2,500 and 100). Only ATIS carries utterance IDs. Mapping by text works for LibriSpeech but would be ambiguous for CommonVoice, where the same sentence is recorded by several speakers.
- Not verified here (from memory): licensing for WSJ, SWBD, CHiME-4, ATIS and LRS2, the CORAAL license (only community HF mirrors were checked), TED-LIUM 3's CC BY-NC-ND license, and the LibriSpeech test durations (5.4 h and 5.1 h). The 401 for Common Voice 5.1 and TED-LIUM on HF may be an access change rather than a removal.
- SLUE test annotations reached only 0.79 micro-F1 agreement between the two passes, so the entity labels are somewhat noisy. normalized_text spells out numbers, which needs careful normalisation against Whisper/Qwen output.
- The SLUE HF repo is gated (auto-approve), so scripts need an HF token. The ASAPP zip is the blind version without test labels.

## Details

The three candidate evaluation sources are covered below: (A) SLUE-VoxPopuli NER, (B) LibriSpeech rare-word biasing lists from Le et al. 2021, and (C) HyPoradise. Checked on 2026-11-11 against arXiv, HF Hub and raw.githubusercontent. Numbers marked *computed* come from my own scripts run on the downloaded text files. No audio was downloaded.

## Short answers
- **(i) HyPoradise domain with audio and little licensing work:** use **LibriSpeech test-clean + test-other** (the HP "Audiobooks" domain) with the **Le et al. biasing lists** for WER, U-WER and B-WER.
  - The audio is CC BY 4.0 and ungated on HF (`openslr/librispeech_asr`); the lists are MIT.
  - OWSM trains on LS train-960 and validates on dev-clean/dev-other, so the test sets are clean.
  - HP's LS 5-best lists can be joined back to LS utterance IDs by exact text match (2,618/2,620 and 2,937/2,939 unique).
  - There is a published OWSM-family reference on the same lists: OWSM-Biasing, arXiv 2506.09448.
- **(ii) Most named-entity occurrences per hour:** use **SLUE-VoxPopuli**.
  - Test: 1,961 annotated NE mentions in 4.9 h, about **400/h**. Dev: 1,819 in 5.0 h, about 364/h.
  - Without QUANT and WHEN (numbers and dates): about 312/h on test and 246/h on dev.
  - LibriSpeech has more "rare words" per hour (about 1,050/h), but they are defined by frequency, not by NE annotation. Words like "cabinet", "drawers", "disadvantages" and "oppressor" all count as rare.
  - HyPoradise has no NE annotation.
- **Suggested setup:** evaluate on both. LS gives the HP-domain B-WER evaluation; SLUE-VoxPopuli test gives the NE-dense evaluation. Together that is about 15.4 h of free (CC BY / CC0) test audio.

## A. SLUE-VoxPopuli NER (Shon et al., ICASSP 2022, arXiv:2111.10367)

### Sizes (paper Table 1; HF `asapp/slue` config `voxpopuli`)
| split | utterances | hours | HF split name |
|---|---|---|---|
| fine-tune | 5,000 | 14.5 | train |
| dev | 1,753 | 5.0 | validation |
| test | 1,842 | 4.9 | test |

- The license is CC0. The card says: *"SLUE-VoxPopuli dataset contains a subset of VoxPopuli dataset and the copyright of this subset remains the same with the original license, CC0 ... we provide named entity annotation ... covered with the same license as CC0."*
- The source is European Parliament speeches; Table 1 calls the speech type "Scripted".

### NE mention counts (paper Table 2 and appendix Table 8)
| combined label (used in eval) | OntoNotes labels | fine-tune | dev | test | distinct phrases (ft/dev/test) |
|---|---|---|---|---|---|
| PLACE | GPE + LOC | 2012 | 642 | 731 | GPE 162/96/120; LOC 56/27/34 |
| QUANT | CARDINAL, MONEY, ORDINAL, PERCENT, QUANTITY | 923 | 327 | 246 | CARD 137/68/84 ... |
| ORG | ORG | 864 | 259 | 273 | 255/100/126 |
| WHEN | DATE, TIME | 762 | 260 | 186 | DATE 327/154/119 |
| NORP | NORP | 647 | 220 | 348 | 128/60/91 |
| PERSON | PERSON | 272 | 51 | 81 | 201/44/59 |
| LAW | LAW | 250 | 60 | 96 | 156/41/75 |
| **total (computed)** | | **5,730** | **1,819** | **1,961** | |

Per-hour rates (*computed*):

| rate | dev | test |
|---|---|---|
| all 7 classes | 364/h | 400/h |
| PLACE + ORG + NORP + PERSON + LAW | 1,232 mentions (246/h) | 1,529 mentions (312/h) |
| PERSON + ORG + LAW only | 370 (74/h) | 450 (92/h) |
| mentions per utterance | about 1.04 | about 1.06 |

- EVENT, FAC, LANGUAGE, PRODUCT and WORK_OF_ART are discarded.
- Test-set annotation quality: two annotation passes; *"The second pass achieved an micro-averaged F1 score of 0.79 when evaluated against the first pass."*

### Label availability and HF details
- The HF card says **"(Jan. 8 2024) Test set labels are released"**. The repo (last modified 2024-01-12) contains `data/voxpopuli/{fine-tune,dev,test,test_blind}.tsv`, `data/voxpopuli/audio/{fine-tune,dev,test}.zip` and parquet files `voxpopuli/{train,validation,test}-*.parquet`.
- The repo is **gated = "auto"** (accept the terms while logged in). Anonymous TSV downloads return HTTP 401; README.md is readable.
- Fields:
  - `normalized_text` is the text used for evaluation: lowercase, numbers spelled out.
  - `raw_text` is the original text.
  - `raw_ner` and `normalized_ner` use the 18 OntoNotes types.
  - `raw_combined_ner` and `normalized_combined_ner` use the 7 classes. `normalized_combined_ner` is used in standard evaluation. Each NER field holds lists of type, start (character offset) and length.
- The ASAPP zip `https://public-dataset-model-store.awsdev.asapp.com/users/sshon/public/slue/slue-voxpopuli_v0.2_blind.zip` still answers HTTP 200: 398,450,006 bytes, Last-Modified 2022-09-26. It is the **blind** release (no test labels) that `slue-toolkit/scripts/download_datasets.sh` fetches.
- **`asapp/slue-phase-2`, config `vp_nel`, is ungated.** It has validation 1,750 and test 1,838 utterances with audio, `word_timestamps` (word, start_sec, end_sec) and `ne_timestamps` (ne_label, start_char_idx, char_offset, start_sec, end_sec). That gives entity time spans for checking the span-cropping tool.
- Ungated mirrors of other parts: `qmeeus/slue-voxpopuli` (train + dev parquet only) and `DynamicSuperb/NamedEntityRecognition_SLUE-VoxPopuli`. `Splend1dchan/slue-text` is VoxCeleb, not VoxPopuli.

### Audio
- Sources: the ASAPP zip (ogg), the HF gated zips/parquet, or `facebook/voxpopuli` config `en` (CC0, ungated).
- `facebook/voxpopuli` `en` has validation **1,753** and test **1,842**, the same counts as SLUE dev/test. The paper says: *"We retain the canonical splits provided in the official repository for the dev and test sets. For the fine-tune set, we sample about 15 hours from the official train set."*

### Overlap with OWSM training
From ESPnet `egs2/owsm_v1/s2t1/local/data.sh`; `owsm_v3/s2t1/local/data.sh` is a symlink to it.
```
v3 train_sets: ... data/ami/ihm_train_whisper  data/CommonVoice/train  data/VoxPopuli/train  data/wsj/train_si284_whisper ...
v3 valid_sets: ... data/ami/ihm_dev_whisper    data/CommonVoice/dev    data/VoxPopuli/dev    data/wsj/test_dev93_whisper ...
v1 train_sets: LibriSpeech train-clean-100/360/other-500, TEDLIUM3/train, GigaSpeech XL, SPGISpeech, MuST-C, CoVoST2, AISHELL-1
v1 valid_sets: LibriSpeech dev-clean/dev-other, TEDLIUM3/dev, ...
```
- `prepare_voxpopuli.sh` prepares `splits="train dev test"`, but only train and dev are combined.

| SLUE split | status for OWSM |
|---|---|
| test (= VoxPopuli en test) | **unseen** by OWSM v3, v3.1 and v4 |
| dev (= VoxPopuli en dev) | **OWSM validation data**: no gradient updates, but used for monitoring and selection; a mild leak |
| fine-tune (from VoxPopuli train) | **in OWSM training** |

- OWSM v4 adds 166k h of cleaned YODAS "alongside existing OWSM data". OWSM-CTC v4 1B: 3 epochs on 320k h.
- Unverified: YODAS (YouTube, Creative Commons) or Whisper's undisclosed data could include European Parliament videos.

## B. LibriSpeech rare-word biasing lists (Le et al., Interspeech 2021, arXiv:2104.02194; facebookresearch/fbai-speech, `is21_deep_bias`, MIT)

### Files
All fetched via `https://raw.githubusercontent.com/facebookresearch/fbai-speech/main/is21_deep_bias/<path>`.
- `README.md`, `score.py`
- `words/all_words.count.txt`: training-data words with counts in the audio training set, sorted by count.
- `words/common_words_5k.txt`: 5,000 lines.
- `words/all_rare_words.txt`: 209,291 lines, matching the paper's "209.2K rare words".
- `ref/test-clean.biasing_{100,500,1000,2000}.tsv`: 3.5 MB, 15.9 MB, 31.3 MB, 62.0 MB.
- `ref/test-other.biasing_{100,500,1000,2000}.tsv`: 3.9 MB to 69.4 MB.
- `hyp/` and `results/` folders: example hypotheses and scores. Not listed, because the GitHub API is blocked.
- **No dev-set lists**: `ref/dev-clean.biasing_100.tsv` returns 404.

### TSV format
`uttID \t ref text \t JSON[rare words in ref] \t JSON[biasing list = ref rare words ∪ N distractors]`

Example from test-other:
```
3764-168670-0020	asked jean valjean fauchelevent replied	["fauchelevent"]	["aderke","allows","antonina's",... 101 items]
533-131562-0001	the keys of your cabinet desk drawers ...	["cabinet","drawers"]	[...]
```
The list size is about N plus the number of reference rare words (N=100 gives 100 to 117 entries).

### Counts (*computed*; identical for every N because the reference rare words don't depend on N)
| | test-clean | test-other |
|---|---|---|
| utterances | 2,620 | 2,939 |
| words | 52,576 | 52,343 |
| rare-word tokens | **5,761 (10.96%)** | **5,350 (10.22%)** |
| distinct rare types | 4,250 | 3,838 |
| utterances with ≥1 rare word | 1,980 | 2,141 |
| rare tokens per hour (5.4 h / 5.1 h, unverified durations) | about 1,067/h | about 1,049/h |

The paper says: *"The biasing lists cover 5.8K out of 52.6K words in test-clean and 5.3K out of 52.3K words in test-other (i.e., 10.6% total word coverage)."*

### Definitions (paper, Sec. 2.1)
- Rare words: *"words that fall outside the 5,000 most common words in the audio training set (which account for 90% of all word occurrences)"*.
- Distractors: *"N = {100, 500, 1000, 2000} distractors randomly sampled from the 209.2K rare words in the training vocabulary"*.
- Metrics: *"(1) WER: overall WER measured on all words, (2) U-WER: unbiased WER measured on words NOT IN the biasing list, and (3) B-WER: biased WER measured on words IN the biasing list. Insertion errors are counted toward B-WER if the inserted word is in the biasing list and U-WER otherwise."*

How `score.py` implements this:
- `biasing_words = set(json.loads(ary[2]))` uses **column 3**, the reference rare words.
- An insertion counts toward B-WER only if the inserted word is one of that utterance's reference rare words. An inserted distractor therefore counts toward U-WER, which differs slightly from the paper text.
- Costs are sclite-style: substitution 4, insertion and deletion 3.
- Usage: `python score.py --refs ref.tsv --hyps hyp.tsv` with hypothesis lines `uttID \t text`.

### Reference numbers
- **OWSM-Biasing (arXiv 2506.09448, Table 2, "same biasing list as [33]")**, WER with B-WER in parentheses:

| model | test-clean N=100 | test-clean N=2000 | test-other N=100 | test-other N=2000 |
|---|---|---|---|---|
| OWSM v3.1 base, no biasing | 3.9 (15.5) | 3.9 (15.5) | 9.5 (32.2) | 9.5 (32.2) |
| OWSM-Biasing base | 3.0 (3.9) | 3.8 (6.9) | 7.9 (11.5) | 9.2 (16.7) |

- **HyPoradise WavLM 1-best scored on these lists** (*computed*, unit-cost alignment):

| | WER | U-WER | B-WER | rare-word S+D errors | correct word in hyps 2–5 |
|---|---|---|---|---|---|
| test-clean | 1.79 | 1.01 | 8.19 | 472 | 192 (41%) |
| test-other | 3.67 | 2.09 | 17.55 | 939 | 277 (29%) |

That is about 87 rare-word errors/h on test-clean and 184/h on test-other: the realistic number of correction opportunities for a strong ASR.

### Caveats
- These are rare words, not NEs.
- The list always contains the answer, so it acts partly as an oracle. Report large N and a no-list condition.
- LibriVox audiobooks are public, so Whisper may have seen the audio (unknown).

## C. HyPoradise (arXiv:2309.15701, NeurIPS 2023 Datasets and Benchmarks)

### Where the data is
- **HF id: `PeacefulData/HyPoradise-v0`**: MIT, not gated, last modified 2024-03-11. `test/test_*.json` are 0.4 to 2.1 MB each; `train/` goes up to 98 MB (`train_other_500.json`).
- Related repos: `PeacefulData/HyPoradise-v1-GigaSpeech` (Whispering-LLaMA, Whisper-tiny), `PeacefulData/Robust-HyPoradise` (Apache-2.0), `PeacefulData/HyPoradise-pilot`.

### ASR used for the N-best lists
- WavLM-large front-end + ESPnet Conformer (433M parameters), fine-tuned on LS-960, with Transformer LM rescoring.
- Whisper-Large (the appendix says "Whisper-LargeV2").
- Beam 60; top-5 kept after removing duplicates.
- The LS files are WavLM output: 1-best WER 1.79 and 3.67 (*computed*), matching the paper's "1.8% by WavLM".
- The paper's Table 2 says "Whisper is employed as acoustic model" for the other test sets.

### Domains
| domain | HP train (pairs) | HP test (paper) | test items in HF file | ID field | 1-best WER, *computed* (paper Whisper baseline) | audio access | OWSM overlap |
|---|---|---|---|---|---|---|---|
| LibriSpeech (audiobooks) | train-960 88,200 | test-clean 2,620; test-other 2,939 | 2,620 / 2,939 | none; text match gives 99.9% unique IDs | 1.79 / 3.67 (WavLM) | **free, CC BY 4.0, HF ungated** | test sets unseen (dev sets = OWSM validation) |
| CHiME-4 (noise) | 8,738 | test-real 1,320 | 1,320 | none | 9.85 (11.1) | needs a WSJ0/LDC license* | not listed in OWSM |
| WSJ (business news) | si284 37,514 | dev93 503 + eval92 333 | 836 | none (has `score`) | 4.90 (4.5) | LDC* | si284 = train; **dev93 = OWSM validation** |
| SwitchBoard (telephone) | 36,539 | eval2000 2,000 | 2,000 | none | 15.61 (15.7) | LDC* | train_nodup = train; eval2000 unseen |
| CommonVoice 5.1 accented (AU/IN/SG/African) | 49,758 | 2,000 **from train-en** | 2,000 | none | 15.42 (14.8) | CC0, but CV 5.1 on HF returns 401 anonymously | CommonVoice/train is in OWSM: **likely seen** |
| TED-LIUM 3 | 47,500 | 2,500 **from train** | **1,155** | none | 4.08 (8.5) | OpenSLR, CC BY-NC-ND*; LIUM/tedlium on HF returns 401 | TEDLIUM3/train in OWSM: **seen** |
| LRS2 (BBC) | 42,940 | 2,259 (rest of the train split) | 2,259 | none | 11.66 (10.1) | BBC agreement* | not listed |
| ATIS (airline) | 3,964 | 809 | 809 | **yes** (e.g. `i09067ss`) | 7.89 (8.3) | LDC* | not listed |
| CORAAL (interviews) | 1,728 | 100 | **170** | none | 25.57 (21.4) | free (Oregon); mirrors tag CC BY-NC-SA 4.0* | not listed |
| **total** | 316,881 | 17,383 | | | | | |

`*` marks licensing from memory, not verified here.

JSON keys:
- LS: `instruction`, `input` (5 hypotheses), `output`.
- Most other domains: `input`, `output`, `input1`, `input2`.
- ATIS: `id`, `input`, `output`, `am_score`.
- WSJ: `input`, `output`, `score`.

### Joining HP LS items to audio and bias lists
This is the script I ran, `scripts/hp_ls_map.py`:
```python
ref = defaultdict(list)
for line in open('ref_test-clean.biasing_100.tsv'):
    uid, text, rare, bias = line.rstrip('\n').split('\t'); ref[text].append(uid)
for it in json.load(open('test_ls_clean.json')):
    ids = ref[' '.join(it['output'].lower().split())]   # 1 id -> unique; 2 ids -> duplicate transcript
```
Result: test-clean 2,618 unique, 2 ambiguous, 0 missing. test-other 2,937 unique, 2 ambiguous, 0 missing.

## Decision matrix
| criterion | SLUE-VoxPopuli | LS + Le et al. lists | other HP domains |
|---|---|---|---|
| Counts as a "HyPoradise domain" | no | **yes** | yes |
| Free audio, low licensing work | yes (CC0; HF gate is click-through) | **yes** (CC BY 4.0, ungated) | only CORAAL, CV and TED-LIUM are free; CV and TED-LIUM are contaminated or no longer on HF; the rest need LDC/BBC agreements |
| Annotated NEs | **yes, 7/18 types; about 400 mentions/h on test** | no (about 1,050 rare words/h, frequency-defined) | no |
| OWSM-clean test | test yes; dev = OWSM validation | test-clean/other yes | CV and TD3 no; WSJ dev93 no |
| Published OWSM baseline on this metric | SLUE ASR/NER baselines (W2V2/HuBERT) | yes (OWSM-Biasing B-WER) | HP GER numbers (Whisper/WavLM) |
| Built-in bias/context list | no (build one from fine-tune NEs or EP glossaries) | yes (N=100 to 2000) | no |
| Entity time spans | yes (slue-phase-2 vp_nel) | no (would need forced alignment) | no |

## Local files
- Raw downloads and the planning-session helper scripts mentioned in this note (rare-word counts, HP-to-LS ID join, HP B-WER) are not included in the repo; W1-B6 re-implements what it needs.
