# Status and minimal usage of the libraries for the audio tools: ESPnet/OWSM v4 (CTC and AED), torchaudio and CTC alternatives, Whisper (HF transformers and faster-whisper), vLLM tool calling for Qwen2.5-7B-Instruct, scoring/normalization, phonetic matching and BM25. Checked 2026-11-11.

_Research notes collected 2026-11-11. [V] = checked against the cited source; [U] = not verified._

## Key facts

- espnet's latest release is 202611 (2026-10-23). It needs Python >=3.12,<3.14 and pins torch>=2.11.0,<2.15 (excluding 2.12.0 and 2.12.1), torchaudio>=2.11.0,<2.12, numpy>=2.0.0 and sentencepiece==0.2.1. espnet-model-zoo is now a hard dependency (its latest is 0.1.11, 2026-09-18, Python >=3.12). [V]  
  Source: https://pypi.org/pypi/espnet/json (METADATA inside https://files.pythonhosted.org/packages/34/9d/251dbf19ae38ec7d9e4eb2ec6b9077d1e590a9c6339cfbfc616c5520d4c2/espnet-202611-py3-none-any.whl); https://pypi.org/pypi/espnet_model_zoo/json
- The OWSM-CTC v4 model card now uses one class, espnet2.bin.s2t_inference.Speech2Text, with best_path() for greedy decoding, __call__ for CTC prefix beam search and decode_long() for long audio. The card commit of 2026-09-20 is titled 'Use the Speech2Text interface of espnet 202610.post1'. Older tutorials that use Speech2TextGreedySearch / batch_decode / decode_long_batched_buffered are out of date. [V]  
  Source: https://huggingface.co/espnet/owsm_ctc_v4_1B/raw/main/README.md ; https://huggingface.co/api/models/espnet/owsm_ctc_v4_1B/commits/main
- espnet2.bin.s2t_inference_ctc.Speech2TextGreedySearch and espnet2.bin.s2t_inference_ctc.Speech2Text are now deprecated wrappers that raise a DeprecationWarning and forward to the new class. Speech2TextGreedySearch.__call__ maps to best_path(), and decode_long_batched_buffered/batch_decode map to decode_long(). [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_inference_ctc.py
- Speech2Text.__init__ takes these args: s2t_train_config, s2t_model_file, lm_train_config, lm_file, ngram_scorer='full', ngram_file, token_type, bpemodel, device='cpu', maxlenratio=0.0, minlenratio=0.0, batch_size=1, dtype='float32', beam_size=5, ctc_weight=0.0, lm_weight=0.0, ngram_weight=0.0, penalty=0.0, nbest=1, normalize_length, quantize_*, partial_ar, use_flash_attn=False, lang_sym='<eng>', task_sym='<asr>', predict_time=False, streaming=False, generate_interctc_outputs=False. On an AED checkpoint, ctc_weight=0 gives attention beam search, 0<ctc_weight<1 gives hybrid search and ctc_weight=1 gives CTC prefix beam search. A CTC-only checkpoint always runs CTC prefix beam search in __call__. best_path() ignores beam/lm/ngram/ctc weights. Setting ctc_weight>0 together with predict_time raises ValueError. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_inference.py
- __call__ returns an n-best list of (text, token, token_int, text_nospecial, hyp), cut to nbest. 'text' keeps OWSM's <eng><asr> markers, so use text_nospecial. Only __call__ (search) can give n-best; best_path gives only the 1-best. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_inference.py ; https://huggingface.co/espnet/owsm_v4_medium_1B/raw/main/README.md
- Speech2Text.ctc_log_probs(speech, batch_size=1, context_len_in_secs=None, lang_sym=None, task_sym=None) returns the CTC head's log posteriors for a whole recording as a numpy array (frames, vocab). It works in training-length (30 s) buffers with 2 s of context by default. The method is in the 202611 wheel. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_inference.py ; espnet-202611 wheel (pypi.org/pypi/espnet/json)
- espnet 202611 adds espnet2.bin.align.ForcedAligner. It is built with from_pretrained(tag) or by wrapping an already-loaded Speech2Text (ForcedAligner(model=s2t)). Calling aligner(speech, [utterances]) returns Segment(text, start, end, score, tokens[Token(text, start, end, score)]), where score is the mean token probability. It runs torchaudio.functional.forced_align on ctc_log_probs, and it raises ValueError when tokens plus blanks between repeats do not fit in the frames. [V]  
  Source: espnet2/bin/align.py inside https://files.pythonhosted.org/packages/34/9d/251dbf19ae38ec7d9e4eb2ec6b9077d1e590a9c6339cfbfc616c5520d4c2/espnet-202611-py3-none-any.whl
- Casing pitfall, stated in ESPnet's own docstring: on espnet/owsm_ctc_v4_1B, 'The sale of the hotels' scores 0.99 and 'THE SALE OF THE HOTELS' scores 0.0000, because 'the vocabulary has no capitalised words and each one breaks into single letters'. The model card's CTCSegmentation example still uses uppercase Kaldi-style text. [V]  
  Source: espnet2/bin/align.py in the espnet-202611 wheel; https://huggingface.co/espnet/owsm_ctc_v4_1B/raw/main/README.md
- espnet2.bin.s2t_ctc_align is deprecated. It forwards, with a DeprecationWarning, to espnet2.bin.s2t_align.CTCSegmentation, which takes fs, ngpu, batch_size, dtype, kaldi_style_text, text_converter, time_stamps, lang_sym, task_sym, context_len_in_secs and device. Its docstring says only batch_size == 1 is implemented, but the card example passes 32. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_ctc_align.py ; espnet2/bin/s2t_align.py in espnet-202611 wheel
- N-gram shallow fusion in ESPnet uses KenLM over the model's own token list (NgramFullScorer/NgramPartScorer(ngram_file, token_list), import kenlm), so the n-gram must be trained on OWSM BPE token sequences, not on words. Neural LM fusion needs an ESPnet LM (lm_train_config/lm_file) built on the same token list. The OWSM cards do not provide an LM. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_inference.py ; espnet2/legacy/nets/scorers/ngram.py in espnet-202611 wheel
- OWSM models are trained on 16 kHz audio with a fixed 30 s duration. For short-form decoding, pad or trim to 30 s (librosa.util.fix_length). OWSM v4 AED uses 8x subsampling, i.e. 80 ms encoder resolution, and the card recommends maxlenratio=1.0. On a CTC-only model, decode_long returns a single (start, end, text) entry because it has no timestamps. [V]  
  Source: https://huggingface.co/espnet/owsm_ctc_v4_1B/raw/main/README.md ; https://huggingface.co/espnet/owsm_v4_medium_1B/raw/main/README.md
- torchaudio's latest release is 2.11.1 (2026-10-28). Its README says it is in a maintenance phase, that some features were deprecated in 2.8 and removed in 2.9, and that 'TorchAudio 2.11 works with torch 2.11 and with every future torch release'. [V]  
  Source: https://pypi.org/pypi/torchaudio/json
- torchaudio.functional.forced_align (with merge_tokens and TokenSpan) is still available. In v2.9.0 it was wrapped in dropping_support (deprecation: 'will be removed in the 2.9 release'). In v2.10.0, v2.11.1 and main that wrapper is gone and it is a plain export again, backed by the C++ op torch.ops.torchaudio.forced_align, CPU+CUDA, batch size 1 only. [V]  
  Source: https://raw.githubusercontent.com/pytorch/audio/v2.9.0/src/torchaudio/functional/__init__.py ; https://raw.githubusercontent.com/pytorch/audio/v2.11.1/src/torchaudio/functional/__init__.py ; https://raw.githubusercontent.com/pytorch/audio/main/src/torchaudio/functional/_alignment.py
- torchaudio.models.decoder.ctc_decoder and cuda_ctc_decoder were wrapped with dropping_class_support/dropping_support in v2.9.0 but are plain lazy exports in v2.11.1 and main. ctc_decoder needs the flashlight-text package and optionally KenLM. flashlight-text's last stable release is 0.0.7 (2024-03-23); dev builds run up to 0.0.8.dev313 (2024-12-20). [V]  
  Source: https://raw.githubusercontent.com/pytorch/audio/main/src/torchaudio/models/decoder/__init__.py ; https://raw.githubusercontent.com/pytorch/audio/v2.9.0/src/torchaudio/models/decoder/__init__.py ; https://pypi.org/pypi/flashlight-text/json
- pyctcdecode's last release is 0.5.0 (2023-01-20). It supports hotwords with hotword_weight, a word-level KenLM (.arpa/.bin) with alpha/beta, and BPE vocabularies, which it detects automatically ('the LM itself ... is still word-based'). It requires numpy<2.0.0, which conflicts with espnet 202611's numpy>=2.0.0. [V]  
  Source: https://pypi.org/pypi/pyctcdecode/json
- The PyPI package 'ctc-forced-aligner' (1.0.2, 2025-02-09) is deskpai's onnxruntime-based project. MahmoudAshraf97's ctc-forced-aligner (MMS-based, romanization) is installed with 'pip install git+https://github.com/MahmoudAshraf97/ctc-forced-aligner.git'. [V]  
  Source: https://pypi.org/pypi/ctc-forced-aligner/json ; https://raw.githubusercontent.com/MahmoudAshraf97/ctc-forced-aligner/main/README.md
- Whisper's generate() in transformers main accepts prompt_ids, described as a 'Rank-1 tensor ... created by passing text to WhisperProcessor.get_prompt_ids ... e.g. custom vocabularies or proper nouns'. prompt_condition_type is 'first-segment' (the default and the only option for short-form) or 'all-segments'. get_prompt_ids prepends <|startofprev|> and raises ValueError if the prompt contains special tokens. [V]  
  Source: https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/whisper/generation_whisper.py ; https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/whisper/tokenization_whisper.py
- For word timestamps, pipe(audio, return_timestamps='word') sets return_token_timestamps=True. Token timestamps come from the alignment_heads cross-attention, and generate() forces attn_implementation='eager' whenever return_token_timestamps is set. [V]  
  Source: https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/pipelines/automatic_speech_recognition.py ; https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/whisper/generation_whisper.py ; https://huggingface.co/openai/whisper-large-v3/raw/main/README.md
- The whisper-large-v3 card recommends these fallback generate_kwargs: temperature=(0.0,0.2,0.4,0.6,0.8,1.0), compression_ratio_threshold=1.35 ('zlib compression ratio threshold (in token space)'), logprob_threshold=-1.0, no_speech_threshold=0.6, condition_on_prev_tokens=False. The generate docstring says these are 'Only relevant for long-form transcription', but in main's code short-form input also goes through generate_with_fallback/_need_fallback. That last point comes from reading the code only; nothing was run. [U]  
  Source: https://huggingface.co/openai/whisper-large-v3/raw/main/README.md ; https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/whisper/generation_whisper.py
- transformers' latest release is 5.22.2 (2026-11-06) and needs Python >=3.11. [V]  
  Source: https://pypi.org/pypi/transformers/json
- faster-whisper 1.2.1 (2025-10-31) depends on ctranslate2>=4.0,<5 (latest 4.9.0, 2026-11-10). WhisperModel.transcribe has initial_prompt, hotwords ('Hotwords/hint phrases to the model. Has no effect if prefix is not None'), word_timestamps, vad_filter, clip_timestamps and hallucination_silence_threshold ('When word_timestamps is True, skip silent periods longer than this threshold'). Its defaults are compression_ratio_threshold=2.4, log_prob_threshold=-1.0, no_speech_threshold=0.6 and condition_on_previous_text=True. BatchedInferencePipeline turns VAD on by default. [V]  
  Source: https://raw.githubusercontent.com/SYSTRAN/faster-whisper/master/faster_whisper/transcribe.py ; https://raw.githubusercontent.com/SYSTRAN/faster-whisper/master/README.md ; https://pypi.org/pypi/faster-whisper/json
- vllm's latest release is 0.33.0 (2026-11-02). It pins torch==2.14.0, torchaudio==2.11.0, transformers>=5.16.1,<5.21.0, xgrammar==0.2.8 and llguidance>=1.7,<1.8, and needs Python >=3.11,<3.15. [V]  
  Source: https://pypi.org/pypi/vllm/json
- The vLLM docs say Qwen2.5's tokenizer_config chat template already supports Hermes-style tool use, so you serve it with '--enable-auto-tool-choice --tool-call-parser hermes'. tool_choice can be 'auto', 'required' (vllm>=0.8.3), 'none' or a named function. 'required' and named calls use the structured-outputs backend and need the parser to be loaded, otherwise the request returns HTTP 400. [V]  
  Source: https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/tool_calling.md
- With tool_choice='auto', vLLM only constrains tool-call arguments by grammar when the tool sets strict: true or the server sets --tool-strict-level (auto|function|parameter); otherwise 'arguments may occasionally be malformed'. VLLM_ENFORCE_STRICT_TOOL_CALLING defaults to true. These docs are from main and may describe features newer than 0.33.0. [U]  
  Source: https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/tool_calling.md
- vLLM's guided_json/guided_regex/guided_choice/guided_grammar/guided_decoding_backend fields were removed in v0.12.0. Use extra_body={'structured_outputs': {'json'|'regex'|'choice'|'grammar': ...}} or response_format={'type':'json_schema',...} instead. The backends are xgrammar and guidance (default 'auto'); lm-format-enforcer is deprecated and will be removed in v0.35.0. [V]  
  Source: https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/structured_outputs.md
- Qwen2.5-7B-Instruct's config.json is set for 32,768 tokens. Its card says vLLM only supports static YaRN, which may hurt short texts, so rope_scaling should be added only when long contexts are needed. [V]  
  Source: https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/raw/main/README.md
- Rough throughput for Qwen2.5-7B BF16 with vLLM: about 60-100 output tok/s for a single stream on an A100-80GB and about 2-5k tok/s aggregate with 32-128 concurrent requests. An L40S is roughly 40-60% of that for decode (memory-bandwidth bound). These are estimates, not measured or sourced in this session. [U]  
  Source: estimate (no source fetched); compare https://pypi.org/pypi/vllm/json for version
- jiwer 4.0.0 (2025-06-19) API: wer/cer/mer/wil, process_words/process_characters (alignment chunks), visualize_alignment, visualize_error_counts, and Compose transforms passed as reference_transform/hypothesis_transform. Since 4.0, empty references are allowed (wer('', '') == 0, and every word of a non-empty hypothesis counts as an insertion). [V]  
  Source: https://raw.githubusercontent.com/jitsi/jiwer/master/README.md ; https://raw.githubusercontent.com/jitsi/jiwer/master/docs/usage.md ; https://pypi.org/pypi/jiwer/json
- whisper-normalizer 1.0.1 (2026-11-10) provides 'from whisper_normalizer.english import EnglishTextNormalizer', BasicTextNormalizer and a new multilingual Normalizer(code). In transformers, WhisperTokenizer.normalize(text) applies EnglishTextNormalizer(self.english_spelling_normalizer), loaded from normalizer.json, and basic_normalize is a static method. [V]  
  Source: https://pypi.org/pypi/whisper-normalizer/json ; https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/whisper/tokenization_whisper.py
- jellyfish 1.3.0 (2026-10-16, Python >=3.11) provides levenshtein_distance, damerau_levenshtein_distance, hamming_distance, jaccard_similarity(ngram_size), jaro_similarity, jaro_winkler_similarity and match_rating_comparison, plus the phonetic encoders soundex, metaphone, nysiis and match_rating_codex. [V]  
  Source: https://raw.githubusercontent.com/jamesturk/jellyfish/main/docs/functions.md ; https://pypi.org/pypi/jellyfish/json
- g2p_en 2.1.0 (2019-12-31, unmaintained) is used as G2p()(text), which returns ARPAbet with stress marks and ' ' word separators; it depends on nltk, inflect and distance. phonemizer 3.6.0 (2026-11-02) offers espeak, espeak-mbrola, festival and segments backends, and the espeak backend needs the espeak-ng system package. rank-bm25 0.2.2 (2022-02-16) provides BM25Okapi; bm25s 0.3.16 (2026-10-28) is an actively maintained, faster alternative. [V]  
  Source: https://pypi.org/pypi/g2p_en/json ; https://pypi.org/pypi/phonemizer/json ; https://pypi.org/pypi/rank-bm25/json ; https://pypi.org/pypi/bm25s/json
- whisperx 3.8.6 pins torch~=2.8.0 and torchaudio~=2.8.0, so it cannot share an environment with espnet 202611 (torch>=2.11). nemo_toolkit's latest is 3.0.0 (2026-08-07, torch>=2.6). NeMo's forced aligner (NFA) and CTC word-boosting features were not checked this session. [V]  
  Source: https://pypi.org/pypi/whisperx/json ; https://pypi.org/pypi/nemo_toolkit/json

## Implications for the plan

- Pin espnet==202611 (Python 3.12, torch 2.14.x, torchaudio 2.11.x) and write all OWSM code against the unified espnet2.bin.s2t_inference.Speech2Text. Do not copy pre-Sept-2026 OWSM-CTC tutorials (Speech2TextGreedySearch, s2t_ctc_align); they only work through deprecation shims.
- Build the CTC verifier on Speech2Text.ctc_log_probs plus either espnet2.bin.align.ForcedAligner(model=s2t) for Viterbi scores and per-token times, or torch.nn.functional.ctc_loss for a full-sum log-likelihood. Score candidate minus original hypothesis on the same cached log-probs to get a likelihood-ratio feature the agent can use for accept/abstain.
- Write every candidate the way OWSM writes it (mixed case) before scoring. Uppercase or Kaldi-style text scores about 0 on owsm_ctc_v4_1B. Practical rule: copy the casing pattern of OWSM's own hypothesis, or score lowercase and Title-case variants and keep the max.
- Get low-confidence spans and their timestamps for free: force-align OWSM's own 1-best with ForcedAligner and treat tokens with low per-token probability as suspicious. Their start/end times give the crop boundaries for the Whisper span re-decoding tool.
- Do not cache full-vocabulary posteriors for whole test sets. Size is about seconds x frames_per_sec x vocab x 2 bytes, and with a vocab of roughly 50k (not verified) that is GBs per hour of audio. Recompute per utterance on demand (one encoder pass), keep an in-memory LRU, or store only the top-k per frame.
- The 'different LM weight' tool has no shipped LM to work with. Realistic replacements within 5 weeks: (a) re-decode with the OWSM v4 AED model at different ctc_weight values (0 / 0.3 / 1.0) to get n-best diversity; (b) a BPE-token KenLM built from in-domain text (Earnings-21/ConEC contexts) via ngram_file/ngram_weight; (c) pyctcdecode hotword decoding over OWSM-CTC log-probs in a separate env (numpy<2 pin, and OWSM special tokens must be handled). Otherwise drop the tool.
- Use two environments. Env A runs vLLM 0.33.0 (torch==2.14.0, transformers<5.21) as an OpenAI-compatible server. Env B holds espnet 202611, transformers, faster-whisper, jiwer and the phonetic libraries, and exposes the audio tools as Python functions or a small HTTP server. Keep pyctcdecode and whisperx out of env B.
- For the agent loop: serve Qwen2.5-7B-Instruct with '--enable-auto-tool-choice --tool-call-parser hermes', set strict: true on tool schemas (or --tool-strict-level parameter if the 0.33.0 CLI has it), use temperature 0, and force the final accept/abstain decision through structured_outputs JSON (a schema with an enum action and a span/replacement).
- For Whisper span re-decoding: pad crops by about 0.5-1 s of context on each side, set language='en' and task='transcribe', and put the bias terms or neighbouring OWSM text in prompt_ids (HF) or initial_prompt/hotwords (faster-whisper). Gate outputs on avg logprob, no_speech_prob and compression ratio, and never accept a Whisper-proposed entity without an OWSM-CTC alignment check. That check is also how abstention works.
- Scoring: jiwer 4 with Whisper EnglishTextNormalizer (from whisper_normalizer or tokenizer.normalize) applied to both reference and hypothesis. Compute entity-level metrics such as NE recall/precision or entity WER on normalized strings, and normalize bias lists the same way.
- Candidate generation for entity lookup: build multiple keys per bias-list entry (words, character n-grams, jellyfish metaphone/nysiis, g2p_en ARPAbet phone n-grams), retrieve with bm25s or rank_bm25, rerank with phone edit distance, then verify with CTC alignment. The verification step is what makes the abstention decisions defensible.

## Risks and caveats

- Nothing was executed: no model, wheel code or audio was run. The facts come from source code, PyPI metadata and model cards as of 2026-11-11, so runtime behaviour such as Whisper short-form fallback, ForcedAligner on crops and OWSM text_prev biasing is untested.
- vLLM documentation was read from the main branch and may describe features newer than the 0.33.0 release (e.g. --tool-strict-level and the strict-tool semantics). Check with `vllm serve --help` in the installed version.
- The vLLM throughput figures are rough estimates with no source fetched.
- OWSM-CTC v4 vocabulary size, encoder frame rate and exact output style (punctuation, casing on AMI) were not checked. Read s2t.frames_per_sec and len(s2t.s2t_model.token_list), and inspect a few outputs.
- Possible bf16 failure in Speech2Text.ctc_log_probs (.numpy() on a bfloat16 tensor) is inferred from code reading. Use float16 or float32 for the scoring tool.
- The transformers Whisper generate docstring and code disagree on whether the fallback thresholds apply to short-form. Test on a handful of crops before relying on them.
- The torchaudio I/O status in 2.11 (torchaudio.load) and the NeMo NFA/word-boosting features were not checked.
- The Qwen function-calling doc URL (QwenLM/Qwen2.5) now redirects to the Qwen3 docs; Qwen2.5 support for the hermes parser is confirmed by the vLLM docs instead.
- g2p_en is from 2019 and may need manual NLTK resource downloads under recent NLTK versions (unverified). pyctcdecode is unmaintained, and its numpy<2 pin blocks co-installation with espnet 202611.

## Details

# Audio-tool libraries: status and minimal usage (checked 2026-11-11)

**How this was checked.** Versions come from the PyPI JSON API on 2026-11-11. API facts come from three places: source files on raw.githubusercontent.com, the **espnet-202611 wheel** (downloaded from PyPI and read with zipfile, not executed), and Hugging Face model cards. Nothing was run: no models or audio were downloaded. Anything marked **(UNVERIFIED)** comes from memory or inference.

---
## 0. Version snapshot (PyPI)

| Package | Latest (upload date) | What matters for this project |
|---|---|---|
| espnet | **202611** (2026-10-23) | Python >=3.12,<3.14 · `torch>=2.11.0,<2.15,!=2.12.0,!=2.12.1` · `torchaudio>=2.11.0,<2.12` · `numpy>=2.0.0` · `sentencepiece==0.2.1` · depends on espnet-model-zoo |
| espnet_model_zoo | 0.1.11 (2026-09-18) | Python >=3.12 |
| torch | 2.15.0 (2026-10-28) | espnet caps it below 2.15, so use 2.14.x |
| torchaudio | 2.11.1 (2026-10-28) | in maintenance mode; "2.11 works with torch 2.11 and every future torch" |
| ctc-segmentation | 1.7.5 (2026-10-17) | backend of `espnet2.bin.s2t_align` |
| pyctcdecode | 0.5.0 (**2023-01-20**, no release since) | **numpy<2.0.0**, which conflicts with espnet |
| flashlight-text | 0.0.7 (2024-03-23); dev builds up to 0.0.8.dev313 (2024-12-20) | backend of torchaudio `ctc_decoder` |
| kenlm | 0.3.0 (2025-04-07) | |
| ctc-forced-aligner (PyPI) | 1.0.2 (2025-02-09) | this is **deskpai's** project, not MahmoudAshraf97's |
| nemo_toolkit | 3.0.0 (2026-08-07) | torch>=2.6 |
| transformers | 5.22.2 (2026-11-06) | Python >=3.11 |
| faster-whisper | 1.2.1 (2025-10-31) | ctranslate2>=4,<5 (ctranslate2 4.9.0 released 2026-11-10) |
| openai-whisper | 20250625 | |
| whisperx | 3.8.6 (2026-05-25) | pins torch~=2.8.0, so keep it out of the espnet env |
| vllm | **0.33.0** (2026-11-02) | `torch==2.14.0`, `torchaudio==2.11.0`, `transformers>=5.16.1,<5.21.0`, `xgrammar==0.2.8`, `llguidance>=1.7,<1.8`; Python >=3.11,<3.15 |
| qwen-agent | 0.0.34 (2026-02-16) | optional; not needed when using vLLM's OpenAI API |
| jiwer | 4.0.0 (2025-06-19) | |
| whisper-normalizer | 1.0.1 (2026-11-10) | Python >=3.11 |
| g2p_en | 2.1.0 (2019-12-31) | nltk, inflect, distance |
| jellyfish | 1.3.0 (2026-10-16) | Python >=3.11 |
| phonemizer | 3.6.0 (2026-11-02) | needs the espeak-ng system package |
| rank-bm25 | 0.2.2 (2022-02-16) | old but works |
| bm25s | 0.3.16 (2026-10-28) | fast and actively maintained |
| sentencepiece | 0.2.3 (2026-11-05) | espnet pins 0.2.1 |

**Environment advice.** torch 2.14.0 with torchaudio 2.11.0 satisfies both espnet 202611 and vllm 0.33.0. Even so, vLLM caps transformers below 5.21, and its pins are strict. The safest setup is two envs:
- **Env A:** `vllm==0.33.0`, running the OpenAI-compatible server.
- **Env B:** Python 3.12, `espnet==202611`, `torch==2.14.*`, `torchaudio==2.11.*`, transformers, faster-whisper, jiwer, whisper-normalizer, jellyfish, g2p_en, bm25s.

pyctcdecode (numpy<2) needs a third env or `--no-deps` at your own risk. Avoid whisperx.

---
## 1. ESPnet / OWSM v4

### 1.1 API change (important)
- Starting with **espnet 202610.post1**, a single class, `espnet2.bin.s2t_inference.Speech2Text`, loads both CTC-only checkpoints (OWSM-CTC) and encoder-decoder ones (OWSM v4). The HF card commit of 2026-09-20 is titled "Use the Speech2Text interface of espnet 202610.post1".
- The old classes in `espnet2.bin.s2t_inference_ctc` (`Speech2Text`, `Speech2TextGreedySearch`) are now wrappers that **raise a DeprecationWarning and forward**:
  - `Speech2TextGreedySearch.__call__` maps to `best_path()`.
  - `decode_long_batched_buffered()` and `batch_decode()` map to `decode_long()`.
- `espnet2.bin.s2t_ctc_align` is deprecated in favour of **`espnet2.bin.s2t_align`** (same `CTCSegmentation` class).
- New: **`espnet2.bin.align.ForcedAligner`**, a forced alignment over any CTC head built on `torchaudio.functional.forced_align`.

All of these are present in the 202611 wheel.

How the class decides what to run (from the class docstring):
```
__call__()   search over this model's scorers: decoder (1-ctc_weight), CTC (ctc_weight), LM (lm_weight), n-gram (ngram_weight)
best_path()  no search: CTC argmax with repeats collapsed (ignores beam_size, lm/ngram/ctc weights)
AED checkpoint: ctc_weight=0 -> attention beam search; 0<w<1 -> hybrid; ctc_weight=1 -> CTC prefix beam search
CTC-only checkpoint: __call__ = CTC prefix beam search (+LM if given); best_path = fast greedy
```

Constructor signature, from the source:
```
Speech2Text(s2t_train_config=None, s2t_model_file=None, lm_train_config=None, lm_file=None,
            ngram_scorer="full", ngram_file=None, token_type=None, bpemodel=None, device="cpu",
            maxlenratio=0.0, minlenratio=0.0, batch_size=1, dtype="float32", beam_size=5,
            ctc_weight=0.0, lm_weight=0.0, ngram_weight=0.0, penalty=0.0, nbest=1,
            normalize_length=False, quantize_s2t_model=False, ..., partial_ar=False, ...,
            use_flash_attn=False, lang_sym="<eng>", task_sym="<asr>", predict_time=False,
            streaming=False, generate_interctc_outputs=False)
```
- `ctc_weight > 0` together with `predict_time=True` raises `ValueError("CTC cannot predict timestamps")`.
- `__call__` returns an n-best list of `(text, token, token_int, text_nospecial, hyp)`, cut to `nbest`. `text` keeps the `<eng><asr>` markers, so use `text_nospecial`.

### 1.2 OWSM-CTC v4: snippets from the model card (https://huggingface.co/espnet/owsm_ctc_v4_1B/raw/main/README.md)

Short-form, verbatim:
```python
import librosa
from espnet2.bin.s2t_inference import Speech2Text

s2t = Speech2Text.from_pretrained(
    "espnet/owsm_ctc_v4_1B",
    device="cuda",
    generate_interctc_outputs=False,
    lang_sym='<eng>',
    task_sym='<asr>',
)

# NOTE: OWSM-CTC is trained on 16kHz audio with a fixed 30s duration. Please ensure your input has the correct sample rate; otherwise resample it to 16k before feeding it to the model
speech, rate = librosa.load("xxx.wav", sr=16000)
speech = librosa.util.fix_length(speech, size=(16000 * 30))

# best_path is CTC best-path (greedy) decoding: one encoder pass, no search.
# Calling s2t(speech) instead runs a CTC prefix beam search, which is far
# slower and takes beam_size, lm_weight and the rest.
res = s2t.best_path(speech)[0]
print(res)
```
Long-form, from the card: `segments = s2t.decode_long("audio.wav", batch_size=16, context_len_in_secs=4)` returns `[(start, end, text)]`. A CTC-only model has no timestamps, so this is a single entry covering the recording. `use_flash_attn=True` only helps when flash-attn is installed and dtype is fp16/bf16.

CTC forced alignment, **verbatim from the card**. The import path still works but now raises a DeprecationWarning; the new path is `from espnet2.bin.s2t_align import CTCSegmentation`.
```python
import soundfile as sf
from espnet2.bin.s2t_ctc_align import CTCSegmentation
from espnet_model_zoo.downloader import ModelDownloader

# Download model first
d = ModelDownloader()
downloaded = d.download_and_unpack("espnet/owsm_ctc_v4_1B")

aligner = CTCSegmentation(
    **downloaded,
    fs=16000,
    ngpu=1,
    batch_size=32,    # batched parallel decoding; reduce it if your GPU memory is smaller
    kaldi_style_text=True,
    time_stamps="auto",     # "auto" can be more accurate than "fixed" when converting token index to timestamp
    lang_sym="<eng>",
    task_sym="<asr>",
    context_len_in_secs=2,  # left and right context in buffered decoding
)

speech, rate = sf.read(
    "./test_utils/ctc_align_test.wav"
)
print(f"speech duration: {len(speech) / rate : .2f} seconds")
text = """
utt1 THE SALE OF THE HOTELS
utt2 IS PART OF HOLIDAY'S STRATEGY
utt3 TO SELL OFF ASSETS
utt4 AND CONCENTRATE ON PROPERTY MANAGEMENT
"""

segments = aligner(speech, text)
print(segments)
```
The OWSM-CTC v3.1 card (espnet/owsm_ctc_v3.1_1B) has the same snippets with the model tag swapped.

Two warnings about this example:
- The uppercase text is a trap for v4. ESPnet's own `align.py` docstring says that on owsm_ctc_v4_1B, "The sale of the hotels" scores 0.99 while "THE SALE OF THE HOTELS" scores 0.0000, because "the vocabulary has no capitalised words and each one breaks into single letters". The times stay roughly right; only the score stops meaning anything.
- The `s2t_align` docstring says "batch_size: Currently, only batch size == 1 is implemented", even though the card passes 32.

### 1.3 OWSM v4 AED (https://huggingface.co/espnet/owsm_v4_medium_1B/raw/main/README.md), verbatim
```python
import librosa
from espnet2.bin.s2t_inference import Speech2Text

s2t = Speech2Text.from_pretrained(
    model_tag="espnet/owsm_v4_medium_1B", lang_sym="<eng>", task_sym="<asr>", beam_size=5
)
# OWSM is trained on 16 kHz; each call decodes 30 s, padded or trimmed
speech, rate = librosa.load("audio.wav", sr=16000, mono=True)
text, token, token_int, text_nospecial, hyp = s2t(speech)[0]
print(text_nospecial)  # `text` keeps OWSM's own <eng><asr> markers
# for a recording longer than 30 s: s2t.decode_long(speech) -> (start, end, text)
```
- Per the card, the v4 AED model uses 8x subsampling (80 ms encoder frames). It recommends `maxlenratio=1.0`; the constructor default is 0.0.
- Other OWSM v4 AED sizes: `owsm_v4_base_102M` and `owsm_v4_small_370M`.

### 1.4 n-best, beam search and LM / n-gram (built from the source)
```python
# n-best from OWSM-CTC: must use __call__ (CTC prefix beam search); best_path is 1-best only
s2t_nb = Speech2Text.from_pretrained("espnet/owsm_ctc_v4_1B", device="cuda",
                                     beam_size=10, nbest=5, lang_sym="<eng>", task_sym="<asr>")
nbest = s2t_nb(speech_30s)            # [(text, token, token_int, text_nospecial, hyp), ...]

# Hybrid CTC/attention on OWSM v4 AED (diversity tool): vary ctc_weight
s2t_h = Speech2Text.from_pretrained("espnet/owsm_v4_medium_1B", device="cuda",
                                    beam_size=10, nbest=5, ctc_weight=0.3, maxlenratio=1.0)

# n-gram shallow fusion: KenLM over the model's *token list* (BPE units), not words
s2t_lm = Speech2Text.from_pretrained("espnet/owsm_ctc_v4_1B", device="cuda",
                                     ngram_file="indomain_bpe.arpa", ngram_scorer="full",  # or "part"
                                     ngram_weight=0.3, beam_size=10)
```
- `NgramFullScorer(ngram_file, token_list)` does `import kenlm`, and `<eos>` is mapped to `</s>`.
- To build the n-gram, train KenLM on in-domain text tokenized with OWSM's sentencepiece BPE model (the `bpemodel` in the downloaded files), one space-separated token sequence per line. **(UNVERIFIED recipe details.)**
- A neural LM needs `lm_train_config`/`lm_file` from an ESPnet LM trained on the same token list. None is published with OWSM.
- Search on a 1B model with roughly 50k vocab is slow compared with `best_path` (vocab size UNVERIFIED).

### 1.5 CTC log-posteriors (in espnet 202611)
```python
lp = s2t.ctc_log_probs("utt.wav", batch_size=8)   # np.ndarray (frames, vocab), log-softmax
# docstring: "Long-form best-path decoding is an argmax over what this returns, and a forced
# alignment (espnet2.bin.align) is a Viterbi path through it: one buffering, read two ways."
```
- Default context is 2 s, rounded to whole encoder frames. Explicit context values must cover whole frames, otherwise you get a ValueError.
- Read the frame rate from `s2t.frames_per_sec`; don't hard-code it.
- **Caching:** size ≈ seconds × frames_per_sec × V × 2 bytes (fp16). With V around 50k this is GBs per hour, so don't cache full matrices for a whole test set. Options: recompute per utterance (one encoder pass), keep an in-process LRU cache, or store the top-k per frame (e.g. k=32) with logsumexp of the rest.
- **(UNVERIFIED) dtype pitfall:** `ctc_log_probs` ends with `.cpu().numpy()`, so building the model with `dtype="bfloat16"` would likely fail there (numpy has no bf16). Use float16 or float32 for the scoring tool.

### 1.6 Verifying candidates with forced alignment / CTC likelihood
```python
import numpy as np, torch, torch.nn.functional as F
from espnet2.bin.s2t_inference import Speech2Text
from espnet2.bin.align import ForcedAligner          # new in 202610+/202611

s2t = Speech2Text.from_pretrained("espnet/owsm_ctc_v4_1B", device="cuda", lang_sym="<eng>", task_sym="<asr>")
aligner = ForcedAligner(model=s2t)                   # reuses the loaded model (no 2nd copy)
seg = aligner(wav_16k, ["We met the Qualcomm team in Snapdragon city."])[0]
print(seg.score)                                     # mean token probability (1.0 = perfect)
for t in seg.tokens: print(t.text, t.start, t.end, t.score)   # per-token time (s) + prob

def ids(text):                                        # same tokenization ForcedAligner uses
    toks = s2t.tokenizer.text2tokens(text)
    return [i for i in s2t.converter.tokens2ids(toks) if i != s2t.s2t_model.blank_id]

def ctc_nll(lp, text):                                # full-sum CTC NLL on cached log-probs
    y = ids(text)
    return F.ctc_loss(torch.from_numpy(lp).float().unsqueeze(1), torch.tensor([y]),
                      torch.tensor([lp.shape[0]]), torch.tensor([len(y)]),
                      blank=s2t.s2t_model.blank_id, reduction="sum", zero_infinity=True).item()

lp = s2t.ctc_log_probs(wav_16k)
llr = ctc_nll(lp, hyp_original) - ctc_nll(lp, hyp_candidate)   # >0: candidate more likely
```
- `ForcedAligner.from_pretrained("espnet/owsm_ctc_v4_1B", device="cuda")` also works; it loads `Speech2Text` itself.
- It raises ValueError when the token count plus blanks between repeated tokens exceeds the frame count. Align against the whole utterance, not tiny crops.
- It warns when the opposite-case variant of the text needs less than half as many tokens.
- `ctc_nll` is my own composition from standard PyTorch, using the tokenizer and converter attributes that ForcedAligner relies on.

Other aligners:
- `ctc-segmentation` (via `s2t_align`) gives a per-utterance confidence from a windowed search.
- MahmoudAshraf97's ctc-forced-aligner is installed from git (`pip install git+https://github.com/MahmoudAshraf97/ctc-forced-aligner.git`). Its API is `load_alignment_model`, `generate_emissions`, `preprocess_text(romanize=True, language="eng")`, `get_alignments`, `get_spans`, `postprocess_results`. It uses a separate MMS wav2vec2 model, so it is not OWSM's own likelihood.

**Idea (UNVERIFIED effect):** OWSM accepts `text_prev` (a prompt). For CTC-only models the prompt is fed to the encoder. Passing a bias list as `text_prev` could be a cheap biasing tool, but its effect on entities is untested.

---
## 2. torchaudio and CTC decoders
- **Status:** the torchaudio README says the project is in maintenance; some features were deprecated in 2.8 and removed in 2.9 (see pytorch/audio issue #3902).
- **`forced_align`:** in **v2.9.0** it was wrapped in `dropping_support`, whose message is "deprecated from version 2.8. It will be removed in the 2.9 release". In **v2.10.0, v2.11.1 and main the wrapper is gone**, and `forced_align`, `merge_tokens` and `TokenSpan` are normal exports. Notes:
  - It calls `torch.ops.torchaudio.forced_align` (CPU/CUDA, TorchScript) and supports only batch_size==1.
  - The targets must not contain the blank id.
  - It requires `T >= L + repeats`.
  - ESPnet's ForcedAligner depends on it.
- **`torchaudio.models.decoder.ctc_decoder`** (flashlight beam search with lexicon/KenLM) and `cuda_ctc_decoder`: wrapped with `dropping_class_support` in v2.9.0, but plain lazy exports in v2.11.1/main. The import error says "CTC Decoder suit requires flashlight-text package and optionally KenLM". Use torchaudio 2.11.x to avoid the 2.9 warnings.
- **I/O:** v2.9 had a separate I/O deprecation message (moving to TorchCodec). I did not check whether `torchaudio.load` still exists in 2.11, so use soundfile/librosa, as ESPnet does. **(UNVERIFIED)**
- **pyctcdecode 0.5.0** (verbatim API from the README):
  ```python
  decoder = build_ctcdecoder(labels, kenlm_model_path="/my/dir/kenlm_model.arpa", alpha=0.5, beta=1.0)
  text = decoder.decode(logits, hotwords=["looney tunes", "anthropomorphic"], hotword_weight=10.0)
  ```
  - A BPE vocabulary with `▁` prefixes is detected automatically, but the LM stays word-level.
  - Problems for us: no release since 2023, and `numpy<2.0.0` conflicts with espnet 202611.
  - **(UNVERIFIED):** OWSM's token list contains many special tokens (languages, tasks, timestamps), which you would have to map to "" or mask.
- **NeMo** 3.0.0 has its own CTC/TDT models with forced alignment (NFA) and context-biasing tooling. The details were not verified this session, and it is overkill when the ASR is OWSM.

---
## 3. Whisper large-v3

### 3.1 HF transformers 5.22
```python
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline
mid = "openai/whisper-large-v3"
model = AutoModelForSpeechSeq2Seq.from_pretrained(mid, torch_dtype=torch.float16).to("cuda")  # v5 may prefer dtype= (UNVERIFIED)
proc = AutoProcessor.from_pretrained(mid)

# (a) full-utterance / span re-decode with vocabulary prompt
feats = proc(crop_16k, sampling_rate=16000, return_tensors="pt").input_features.to("cuda", torch.float16)
prompt_ids = proc.get_prompt_ids("Qualcomm, Snapdragon, EBITDA", return_tensors="pt").to("cuda")
out = model.generate(feats, language="en", task="transcribe", prompt_ids=prompt_ids, num_beams=5,
                     temperature=(0.0, 0.2, 0.4, 0.6, 0.8, 1.0), compression_ratio_threshold=1.35,
                     logprob_threshold=-1.0, no_speech_threshold=0.6, condition_on_prev_tokens=False)
text = proc.batch_decode(out, skip_special_tokens=True)[0]   # check prompt is stripped on 1 example

# (b) word timestamps (from the model card)
pipe = pipeline("automatic-speech-recognition", model=model, tokenizer=proc.tokenizer,
                feature_extractor=proc.feature_extractor, torch_dtype=torch.float16, device="cuda:0")
result = pipe(sample, return_timestamps="word"); print(result["chunks"])
```
What the docs and code say:
- **prompt_ids:** "can be used to provide or 'prompt-engineer' a context for transcription, e.g. custom vocabularies or proper nouns". `prompt_condition_type`: 'first-segment' (the default, and the only option for short-form) or 'all-segments' (long-form, needs `condition_on_prev_tokens`). `get_prompt_ids` prepends `<|startofprev|>` and raises ValueError if the prompt contains special tokens.
- **Word timestamps:** the pipeline's `return_timestamps="word"` sets `return_token_timestamps=True`. `generate()` then forces `attn_implementation="eager"` (cross-attention `alignment_heads`), so it is slower and ignores sdpa/flash for that call.
- **Fallback thresholds:** the large-v3 card recommends the fallback `generate_kwargs` above (compression ratio 1.35 is "in token space"). The docstring says the thresholds are "Only relevant for long-form transcription". In main's code, though, short-form also goes through `generate_with_fallback` and `_need_fallback`. **(Code reading only; test on a few crops.)**
- `torch.compile` gives about a 4.5x speed-up per the card, but it is incompatible with chunked long-form and FA2.

### 3.2 faster-whisper 1.2.1 (CTranslate2)
```python
from faster_whisper import WhisperModel
model = WhisperModel("large-v3", device="cuda", compute_type="float16")   # or "int8_float16"
segments, info = model.transcribe(crop_16k_np, language="en", beam_size=5, word_timestamps=True,
                                  condition_on_previous_text=False, initial_prompt="Bias: Qualcomm, Snapdragon",
                                  hotwords="Qualcomm Snapdragon", vad_filter=False,
                                  hallucination_silence_threshold=2.0)
for s in segments:                     # lazy generator
    print(s.avg_logprob, s.no_speech_prob, s.compression_ratio)
    for w in s.words: print(w.word, w.start, w.end, w.probability)
```
- Defaults: `compression_ratio_threshold=2.4` (text-based, not comparable with HF's 1.35), `log_prob_threshold=-1.0`, `no_speech_threshold=0.6`, `condition_on_previous_text=True` (set it to False).
- `hotwords` has "no effect if prefix is not None".
- `hallucination_silence_threshold` only works with `word_timestamps=True`.
- `clip_timestamps` restricts decoding to given regions, and `vad_filter` is ignored when it is used.
- `BatchedInferencePipeline` turns VAD on by default.

### 3.3 Whisper hallucination on short crops (practical advice, UNVERIFIED as a recipe)
- Whisper pads every input to 30 s, so sub-second crops often produce fillers ("Thank you.", "you") or repeat the prompt.
- Mitigations:
  1. Crop around the low-confidence span with ±0.5–1.0 s of context, snapped to word boundaries from the OWSM alignment.
  2. Force `language="en"`, `task="transcribe"`, no timestamps.
  3. Reject when avg_logprob < −1.0, no_speech_prob > 0.6, the compression ratio is above threshold, or the length is implausible (more than about 5 words/s).
  4. Watch for prompt leakage: if the output equals a bias-list term that is absent from the original span, accept it only when the OWSM CTC log-likelihood ratio favours it.
  5. Treat Whisper outputs as candidates, never as final answers.

---
## 4. vLLM 0.33.0 + Qwen2.5-7B-Instruct
```bash
vllm serve Qwen/Qwen2.5-7B-Instruct --enable-auto-tool-choice --tool-call-parser hermes \
  --max-model-len 16384 --gpu-memory-utilization 0.90
# optional (documented on main; check `vllm serve --help` in 0.33.0): --tool-strict-level parameter
```
- The vLLM docs say: "For Qwen2.5, the chat template in tokenizer_config.json has already included support for the Hermes-style tool use. Therefore, you can use the `hermes` parser".
- `--enable-auto-tool-choice` is mandatory: the parser only loads when it is set.
- `tool_choice` accepts `"auto"`, `"required"` (vllm>=0.8.3), `"none"` or a named function. Named and required calls use the structured-outputs backend (the first call compiles a grammar) and return HTTP 400 if no parser is loaded.
- Under `"auto"`, arguments are grammar-constrained only for tools with `"strict": true` or with a server floor (`--tool-strict-level auto|function|parameter`; `VLLM_ENFORCE_STRICT_TOOL_CALLING` defaults to true). Otherwise "arguments may occasionally be malformed".
```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="EMPTY")
TOOLS = [{"type": "function", "function": {"name": "ctc_score", "strict": True,
          "description": "Score candidate transcripts against the audio with OWSM-CTC forced alignment",
          "parameters": {"type": "object", "properties": {"utt_id": {"type": "string"},
                          "candidates": {"type": "array", "items": {"type": "string"}}},
                          "required": ["utt_id", "candidates"], "additionalProperties": False}}}]
r = client.chat.completions.create(model="Qwen/Qwen2.5-7B-Instruct", messages=msgs, tools=TOOLS,
                                   tool_choice="auto", temperature=0.0)
calls = r.choices[0].message.tool_calls          # [.function.name, .function.arguments (JSON str)]
# append {"role":"assistant","tool_calls":...} and {"role":"tool","tool_call_id":id,"content":json.dumps(result)}

# final decision with guaranteed JSON (guided_json was REMOVED in v0.12.0):
schema = {"type": "object", "properties": {"action": {"enum": ["accept", "abstain"]},
          "span": {"type": "string"}, "replacement": {"type": "string"}}, "required": ["action"]}
r = client.chat.completions.create(model="Qwen/Qwen2.5-7B-Instruct", messages=msgs,
        extra_body={"structured_outputs": {"json": schema}})   # or response_format={"type":"json_schema","json_schema":{"name":"decision","schema":schema}}
```
- Structured-output backends are xgrammar and guidance (default `auto`). lm-format-enforcer is deprecated and will be removed in v0.35.0. Other forms: `{"choice": [...]}`, `{"regex": ...}`, `{"grammar": ...}`.
- Qwen2.5-7B-Instruct's config covers 32,768 tokens. Add YaRN only when needed, because vLLM's static YaRN can hurt short texts.
- **Throughput (UNVERIFIED estimate):**
  - A100-80GB, BF16 7B: about 60–100 tok/s for one stream, and about 2–5k output tok/s aggregate with 32–128 concurrent requests. Prefill runs at roughly 10k+ tok/s.
  - L40S (48 GB, about 0.86 TB/s): roughly 40–60% of A100 decode speed.
  - Example budget: 3k utterances × 4 turns × 150 output tokens ≈ 1.8M tokens, about 15 min on one A100 if requests run concurrently. Whisper-large-v3 re-decoding is likely the bigger cost.
  - Run agents concurrently (asyncio) rather than one after another.

---
## 5. Normalization and scoring
```python
import jiwer
from whisper_normalizer.english import EnglishTextNormalizer      # whisper-normalizer 1.0.1
norm = EnglishTextNormalizer()
wer = jiwer.wer([norm(r) for r in refs], [norm(h) for h in hyps])
out = jiwer.process_words([norm(r) for r in refs], [norm(h) for h in hyps])  # .wer .substitutions .alignments
print(jiwer.visualize_alignment(out))
```
- Alternatively, `WhisperTokenizer.normalize(text)` applies `EnglishTextNormalizer(self.english_spelling_normalizer)` from the checkpoint's normalizer.json. `basic_normalize(text, remove_diacritics=False)` is a static method.
- jiwer 4 also offers `cer`, `mer`, `wil`, `process_characters`, `visualize_error_counts`, and `jiwer.Compose([...])` passed as `reference_transform`/`hypothesis_transform`. Since 4.0, empty references are allowed (`wer('', '') == 0`, and a non-empty hypothesis counts as insertions).
- **Pitfalls:**
  - OWSM v4 writes mixed case (and probably punctuation; check on samples), while AMI/LibriSpeech references are uppercase or unpunctuated (UNVERIFIED per dataset). Always normalize both sides.
  - The Whisper normalizer also rewrites numbers and spellings (e.g. "twenty five" becomes "25", British spellings become American). Apply the same normalizer to entity lists before entity matching.
  - Report entity-level metrics (NE recall/precision, entity WER on the reference NE spans) next to overall WER.

---
## 6. Phonetic fuzzy matching and BM25
```python
from g2p_en import G2p                      # 2.1.0 (2019); first run needs NLTK data (cmudict, POS tagger)
g2p = G2p(); phones = [p for p in g2p("Snapdragon") if p != " "]   # ARPAbet with stress, e.g. 'AE1'
import jellyfish                             # 1.3.0
jellyfish.metaphone("Qualcomm"), jellyfish.nysiis("Qualcomm"), jellyfish.soundex("Qualcomm")
jellyfish.jaro_winkler_similarity("kwalcom", "qualcomm"), jellyfish.damerau_levenshtein_distance(a, b)
from phonemizer import phonemize             # 3.6.0; needs `apt-get install espeak-ng`
ipa = phonemize(["Snapdragon"], language="en-us", backend="espeak", strip=True)   # signature from memory
from rank_bm25 import BM25Okapi              # 0.2.2
bm25 = BM25Okapi([doc.split() for doc in keys]); top = bm25.get_top_n(query.split(), keys, n=10)
# bm25s 0.3.16 is the faster maintained option:  pip install "bm25s[core]"
```
- jellyfish functions:
  - comparison: levenshtein_distance, damerau_levenshtein_distance, hamming_distance, jaccard_similarity(ngram_size), jaro_similarity, jaro_winkler_similarity, match_rating_comparison;
  - phonetic: soundex, metaphone, nysiis, match_rating_codex.
- **Recipe:**
  1. Index each bias entry under several keys: lowercased words, character 3-grams, metaphone/nysiis codes, and stress-stripped ARPAbet phone bigrams/trigrams.
  2. Retrieve the top-k with BM25.
  3. Rerank with phone edit distance (Levenshtein over phone lists) plus Jaro-Winkler.
  4. Pass the top 3–5 to the agent, which verifies them with `ctc_score`.
- **Pitfalls:**
  - g2p_en is unmaintained, and recent NLTK versions renamed resources (e.g. `averaged_perceptron_tagger_eng`), so download the NLTK data in setup. **(UNVERIFIED)**
  - g2p_en uses a neural fallback for OOV words, so rare entity names can come out with odd pronunciations.
  - Metaphone and Soundex are English-centric and coarse: use them for recall, not for decisions.

---
## 7. Consolidated pitfalls
1. **Casing:** the OWSM-CTC v4 vocabulary is mixed-case, and uppercase text breaks into letters with a CTC score of about 0. Render candidates in model-style casing before scoring, despite the card's uppercase example.
2. **Old APIs:** `Speech2TextGreedySearch`, `batch_decode`, `decode_long_batched_buffered` and `s2t_ctc_align` are deprecated shims (espnet ≥ 202610.post1).
3. **Input format:** 16 kHz only, with a 30 s window. Pad short-form input with `fix_length` (`__call__` pads and trims by itself). `best_path` ignores beam, LM and n-gram settings, so n-best requires `__call__`.
4. **No OWSM LM ships.** An n-gram must be over BPE tokens, and `ctc_weight>0` cannot be combined with `predict_time`.
5. **Alignment needs enough frames:** tokens plus repeats must be ≤ frames, so align full utterances, not sub-second crops.
6. **Use torchaudio 2.11.x,** not 2.9.0, to avoid deprecation warnings on `forced_align`/`ctc_decoder`. Prefer soundfile/librosa for I/O.
7. **Dependency conflicts:** pyctcdecode (numpy<2) and whisperx (torch 2.8) conflict with espnet 202611. vLLM 0.33.0 pins torch 2.14.0 and transformers<5.21, so use separate envs.
8. **Different compression-ratio scales:** HF's large-v3 card uses 1.35 (token space); faster-whisper and openai-whisper use 2.4. Don't mix them.
9. **Whisper word timestamps force eager attention.** Prompts can leak into the transcript, so always verify against OWSM.
10. **Old vLLM code breaks:** `guided_json` and related fields were removed in v0.12.0, so use `structured_outputs`. With `tool_choice="auto"`, arguments are unconstrained unless tools are `strict`.
11. **Wrong PyPI package:** `pip install ctc-forced-aligner` installs a different project (deskpai).
12. **Not verified this session (nothing was run):** vLLM throughput, OWSM vocab size and frame rate (read `s2t.frames_per_sec`), and the bf16 `.numpy()` failure.
