# Model facts: OWSM-CTC v4, OWSM v4, OWLS (all checkpoints), Whisper large-v3 and turbo, Qwen2.5 and Llama 3.x. Covers sizes, architecture, English WERs, ESPnet inference API, training-data overlap with the evaluation sets, and GPU memory.

_Research notes collected 2026-11-11. [V] = checked against the cited source; [U] = not verified._

## Key facts

- The arXiv export API confirms these IDs: 2309.13876 = OWSM v1-v3 (ASRU 2023); 2401.16658 = OWSM v3.1 (INTERSPEECH 2024); 2402.12654 = OWSM-CTC (ACL 2024); 2406.09282 = OWSM v3.2 'On the Effects of Heterogeneous Data Sources' (INTERSPEECH 2024); 2502.10373 = 'OWLS: Scaling Laws for Multilingual Speech Recognition and Translation Models' (Chen et al., v1 2025-02-14); 2506.00338 = OWSM v4 (INTERSPEECH 2025). [V]  
  Source: https://export.arxiv.org/api/query?id_list=2401.16658,2402.12654,2506.00338,2502.10373,2309.13876,2406.09282
- espnet/owsm_ctc_v4_1B has 1.01B params (fp32 .pth of 4.046 GB). It is encoder-only: an E-Branchformer CTC encoder with 27 blocks, d=1024, 16 heads and FFN/cgMLP 4096, plus self-conditioned intermediate CTC at layers 6, 12, 15 and 21. A 4-layer 512-d Transformer prompt encoder is cross-attended every 3rd layer. Input is 128 mel bins with conv2d8 subsampling (80 ms frames). Vocabulary is 50k unigram BPE, the window is a fixed 30 s, and text_prev was applied in training with probability 0.5. License is CC-BY-4.0. [V]  
  Source: https://huggingface.co/espnet/owsm_ctc_v4_1B/raw/main/exp/s2t_train_owsmctc_ebf27_conv2d8_size1024_mel128_bs320_raw_bpe50000/config.yaml
- OWSM v4 training: about 700k steps (about 3 epochs) on 320k h. That is OWSM v3.2 data plus 166k h of cleaned YODAS (75 languages, CTC-score quantile threshold 0.10), split as 290k h ASR and 30k h ST. Models: AED base 0.10B, small 0.37B and medium 1.02B (E-Branchformer encoder with Transformer decoder), and OWSM-CTC v4 1.01B. All use 128 mel bins and 8x subsampling (80 ms). The OWSM v4 medium config trains on 'train_3.2_and_yodas0.10' with ctc_weight 0.3. [V]  
  Source: https://arxiv.org/html/2506.00338 (Table 4, Sec 2.2); https://huggingface.co/espnet/owsm_v4_medium_1B/raw/main/exp/s2t_train_conv2d8_size1024_e18_d18_mel128_raw_bpe50000/config.yaml
- OWSM v4 paper, Table 7 (HF Open ASR Leaderboard, greedy decoding, RTFx on H100). OWSM-CTC v4: avg 7.44, RTFx 791, AMI 13.09, Earnings22 13.89, GigaSpeech 10.83, LS-clean 2.56, LS-other 4.86, SPGISpeech 2.56, 'Web-Presentation' 4.40, VoxPopuli 7.34. Whisper-large-v3: avg 7.47, AMI 16.00, Earnings22 11.39, GigaSpeech 10.10, LS 2.01/3.92, SPGI 2.95, Web-Pres 3.84, VoxPopuli 9.51. OWSM-CTC v3.1: avg 8.12, AMI 15.66, Earnings22 13.73. AED OWSM models were not decoded because ESPnet has no batched beam search. [V]  
  Source: https://arxiv.org/html/2506.00338
- The HF model-card eval YAML for owsm_ctc_v4_1B (dated 2025-01-16) gives Open ASR Leaderboard values: mean WER 7.42, RTFx 453.97, AMI 13.1, Earnings22 13.66, GigaSpeech 10.83, LibriSpeech clean 2.59 / other 4.89, SPGISpeech 2.55, TED-LIUM 4.43, VoxPopuli 7.35. [V]  
  Source: https://huggingface.co/espnet/owsm_ctc_v4_1B/raw/main/.eval_results/open_asr_leaderboard.yaml
- Long-form English WER on a web-presentation corpus (OWSM v4 Table 5): OWSM-CTC v4 3.3; Whisper-large-v3 3.4; OWSM v4 medium 4.3 (3.6 with beam 5); v4 small 4.6; v4 base 5.5; OWSM v3.1 medium 5.7. MLS-English: OWSM-CTC v4 6.4, v4 medium 6.4 (5.9 with beam 5), Whisper-large-v3 5.1. FLEURS-eng: OWSM-CTC v4 6.37. [V]  
  Source: https://arxiv.org/html/2506.00338
- OWSM v3.1 medium, English greedy WER with the Whisper normalizer: LS clean 2.4 / other 5.0, TEDLIUM 5.1, VoxPopuli 8.4, SWBD 16.3, CommonVoice 12.6, FLEURS 9.0, MLS 7.1, WSJ 3.5. OWSM-CTC v3.1: LS 2.4/5.2, TEDLIUM 4.9, VoxPopuli 8.6, SWBD 16.9, WSJ 4.2. [V]  
  Source: https://arxiv.org/html/2401.16658 (Table 2); https://arxiv.org/html/2402.12654 (Table 3)
- Zero-shot contextual biasing by text prompt, using 100 bias words from the LibriSpeech biasing lists of Le et al. 2021, greedy, no normalizer. OWSM v3.1 medium B-WER: test-clean 10.61 -> 7.31, test-other 21.12 -> 15.35, while U-WER is roughly maintained. The base model gets worse. For OWLS 9B, test-clean WER goes 1.89 -> 1.72 (B-WER 7.39 -> 5.32) and test-other 4.52 -> 4.47 (B-WER 18.93 -> 11.93). OWLS 0.25B collapses to about 97% WER with the bias prompt. [V]  
  Source: https://arxiv.org/html/2401.16658 (Table 9); https://arxiv.org/html/2502.10373 (Appendix F, Table 10)
- OWLS checkpoints on HF, with total params from the cards: owls_025B_180K 0.25B; owls_05B_180K '0.5B'; owls_1B_180K 1.12B; owls_2B_180K 2.30B; owls_4B_180K 4.66B; owls_9B_180K 9.31B; owls_18B_180K 17.64B; owls_18B_360K '18B' (same 18B config). There are also 1B data-scaling models owls_1b_11k, owls_1b_22K, owls_1b_45k and owls_1b_90k, plus *_intermediates repos for 0.25B, 0.5B, 1B, 2B, 4B, 9B and 18B-360K. The paper says '13 models'; HF hosts 12 main checkpoints. [V]  
  Source: https://huggingface.co/api/models?author=espnet&search=owls ; https://huggingface.co/espnet/owls_9B_180K/raw/main/README.md
- OWLS architecture: Transformer encoder-decoder with hybrid CTC/attention (ctc_weight 0.3) and sinusoidal positions. Input is 80 log-Mel bins at 10 ms shift, with 4x conv subsampling (40 ms frames). Vocabulary is 50k BPE, padded to 30 s, with LID, ASR, ST and timestamp tasks. Enc/dec layers, hidden size and heads: 0.25B 8/768/16; 0.5B 16/1024/16; 1B 32/1024/16; 2B 16/2048/64; 4B 36/2048/64; 9B 39/2816/64; 18B 64/3072/64. FFN is 4x hidden. Training ran 675k steps at batch 256 in bf16 with DeepSpeed ZeRO-2. [V]  
  Source: https://arxiv.org/html/2502.10373 (Sec 3.2, Appendix B Table 7); https://huggingface.co/espnet/owls_9B_180K/raw/main/exp_owsm/s2t_train_9b_ds_raw_bpe50000/config.yaml
- OWLS training data: the paper uses the 180K-h OWSM v3.2 dataset ('exact same corpora as OWSM v3.2': 25 corpora, 150K h ASR + 30K h ST, punctuation and casing restored). The 360K model adds 180K h of cleaned YODAS. The HF cards tag 'datasets: owsm_v3.1', and the corpora are the same as v3.1. The 1B data-scaling models are trained on uniformly downsampled 50/25/12.5/6.25% subsets of the 180K set. [V]  
  Source: https://arxiv.org/html/2502.10373 (Sec 3.1, Appendix A, Sec 4.2); https://huggingface.co/espnet/owls_9B_180K/raw/main/README.md
- OWLS .pth checkpoints are stored at 2 bytes/param. The 9B file is 18.616 GB (9.31B params) and the 18B file is 35.287 GB (17.64B). The 18B card says fp32 is 71 GB and recommends at least 80 GB VRAM for fp32 inference. Config plus file size suggest owls_05B is really about 0.65B params (1.307 GB at 2 B/param). [V]  
  Source: https://huggingface.co/api/models/espnet/owls_9B_180K/tree/main?recursive=true ; https://huggingface.co/espnet/owls_18B_180K/raw/main/README.md
- OWLS English results: average WER over 6 domains (AMI, LibriSpeech, SPGISpeech, TED-LIUM, VoxPopuli, GigaSpeech) drops from 12.1 (0.25B) to 6.3 (9B); the per-set numbers are only in Figure 4. LS test-clean: OWLS 1B 2.3, 9B 1.9, 18B 2.0, 18B-360K 2.0, Whisper-large-v3 2.0, Canary 1.5. LS test-other with greedy decoding: 9B 4.52. [V]  
  Source: https://arxiv.org/html/2502.10373 (Sec 4.1, Tables 1-2)
- ESPnet on PyPI is at 202611 (released 2026-10-23) and requires Python >=3.12,<3.14. Its espnet2.bin.s2t_inference.Speech2Text is now one class for both CTC-only and AED checkpoints. best_path() does CTC greedy decoding with no search. __call__ runs a search: attention (ctc_weight=0), hybrid, or CTC prefix beam search for CTC-only models. Constructor arguments include beam_size=5, ctc_weight=0.0, lm_weight, lm_train_config/lm_file, ngram_file/ngram_weight (KenLM n-gram scorer), nbest=1, maxlenratio=0.0, dtype='float32', predict_time and generate_interctc_outputs. decode_long() handles any audio length. Speech2TextGreedySearch and decode_long_batched_buffered are deprecated wrappers. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_inference.py ; https://pypi.org/pypi/espnet/json (wheel espnet-202611 inspected)
- text_prev (prompt) is supported by Speech2Text.best_path, __call__ and batch_decode. For a CTC-only model the prompt goes through the prompt encoder. For an AED model it becomes a decoder prefix after <sop>. In the OWSM-CTC paper, previous-sentence prompts lowered WER, e.g. TEDLIUM 4.95 -> 4.55 and LS-other 5.22 -> 5.10. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_inference.py ; https://arxiv.org/html/2402.12654 (Sec 4.6, Table 8)
- The OWSM-CTC v4 card shows CTC forced alignment with 'from espnet2.bin.s2t_ctc_align import CTCSegmentation' (arguments fs, ngpu, batch_size, kaldi_style_text, time_stamps='auto', lang_sym, task_sym, context_len_in_secs). In espnet 202611 that module is a deprecated forwarder to espnet2.bin.s2t_align.CTCSegmentation. The card also says decode_long on a CTC-only model returns no timestamps, only a single segment covering the recording. [V]  
  Source: https://huggingface.co/espnet/owsm_ctc_v4_1B/raw/main/README.md ; https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_ctc_align.py
- ESPnet loading path: build_model_from_file builds the model, moves it to the device in fp32, then loads the state dict with map_location=device. Speech2Text casts to dtype only afterwards. With device='cuda', the transient GPU peak is about fp32 size plus checkpoint size: roughly 56 GB for OWLS 9B and roughly 106 GB for OWLS 18B. The peak figures are estimates. [U]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/espnet2/bin/s2t_inference.py (and espnet2/tasks/abs_task.py in the espnet-202611 wheel)
- AMI in OWSM v3/v3.1/v3.2/v4 and OWLS training uses the ESPnet egs2/ami/asr1 recipe (mic=ihm). ihm_train is used for training, ihm_dev for validation, and ihm_eval is prepared but not in the training list. The split files have 137 train, 18 dev and 16 eval meetings. Eval meetings: EN2002a-d, ES2004a-d, IS1009a-d, TS3003a-d. Dev meetings: ES2011a-d, IB4001-4004, IB4010-4011, IS1008a-d, TS3004a-d. SDM/MDM channels are not used. Transcripts were lowercased in v3.1. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/egs2/owsm_v1/s2t1/local/data.sh ; https://raw.githubusercontent.com/espnet/espnet/master/egs2/owsm_v3/s2t1/local/prepare_ami.sh ; https://raw.githubusercontent.com/espnet/espnet/master/egs2/ami/asr1/local/split_eval.orig
- VoxPopuli in OWSM v3+ uses the official ASR annotations (asr_{lang}.tsv.gz) for 16 languages including en. split=='train' is used for training, dev for validation, and test is not in the training lists. SLUE-VoxPopuli keeps the canonical VoxPopuli dev and test splits for its dev/test, and samples its fine-tune set (5,000 utts, 14.5 h) from the official train split. So the SLUE fine-tune set is in OWSM training data, SLUE dev is in OWSM's validation set, and SLUE test is unseen. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/egs2/owsm_v3/s2t1/local/prepare_voxpopuli.py ; https://arxiv.org/pdf/2111.10367
- OWSM v1 data, inherited by v3, v3.1, v3.2, v4 and OWLS: LibriSpeech train-clean-100/360 and train-other-500 (dev-clean/dev-other for validation), SPGISpeech train (val for validation), TEDLIUM3 train (dev for validation), GigaSpeech XL, MuST-C v1.2/v2/v3, CoVoST2, AISHELL-1. v2 adds MLS, WenetSpeech and GigaST. v3 adds AMI-IHM, Common Voice 13.0, SWBD/Fisher, FLEURS, VoxPopuli, VCTK, WSJ (dropped in v3.1), Babel, OpenSLR, ReazonSpeech, KsponSpeech and others. Earnings-21/22 do not appear in any OWSM or OWLS corpus list. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/egs2/owsm_v1/s2t1/local/data.sh ; https://arxiv.org/html/2502.10373 (Appendix A Table 6)
- Corpus volumes in the OWSM v3.2 table: AMI 141 h (24K examples), LibriSpeech 897 h, SPGISpeech 4,999 h, TEDLIUM3 472 h, GigaSpeech 12,520 h, VoxPopuli-ASR 1,702 h (16 languages), CommonVoice 16,360 h. The OWLS table lists AMI 100 h, LibriSpeech 960 h, SPGI 5,000 h, TEDLIUM3 500 h, VoxPopuli 1,800 h and CV13 13K h. [V]  
  Source: https://arxiv.org/html/2406.09282 (Table 1); https://arxiv.org/html/2502.10373 (Table 6)
- Whisper large-v3 has 1,543,490,560 params (F16 safetensors) and 128 mel bins. It was trained on 1M h weakly labeled plus 4M h pseudo-labeled audio. Its card shows word-level timestamps via pipe(sample, return_timestamps='word') and chunked long-form decoding via chunk_length_s=30. License is Apache-2.0. Whisper large-v3-turbo has 808,878,080 params; it is a pruned and fine-tuned large-v3 with decoder layers cut from 32 to 4. License is MIT. [V]  
  Source: https://huggingface.co/openai/whisper-large-v3/raw/main/README.md ; https://huggingface.co/openai/whisper-large-v3-turbo/raw/main/README.md ; https://huggingface.co/api/models/openai/whisper-large-v3?expand%5B%5D=safetensors
- Qwen2.5-7B-Instruct: 7,615,616,512 params (BF16; 6.53B excluding embeddings). 28 layers, 28 query heads and 4 KV heads, hidden size 3584. The config sets max_position_embeddings to 32,768. The card claims a full 131,072-token context with YaRN factor 4, and generation up to 8,192 tokens. The chat template supports tool calling (<tools>, <tool_call> and tool_response). License is Apache-2.0. [V]  
  Source: https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/raw/main/README.md ; https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/raw/main/config.json
- Qwen2.5-3B-Instruct: 3,085,938,688 params, 36 layers, 16 query heads and 2 KV heads, 32,768-token context, Qwen Research license. Qwen2.5-1.5B-Instruct: 1,543,714,304 params, 28 layers, 12 query heads and 2 KV heads, 32,768-token context, Apache-2.0. Both have the same tool-calling chat template as the 7B. [V]  
  Source: https://huggingface.co/api/models/Qwen/Qwen2.5-3B-Instruct?expand%5B%5D=safetensors ; https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/raw/main/README.md
- Llama-3.1-8B-Instruct: 8,030,261,248 params, 128k context, BFCL 76.1. Llama-3.2-3B-Instruct: 3,212,749,824 params (3.21B), 128k context, BFCL V2 67.0. Both are gated on HF (manual approval), and both chat templates support tools (custom_tools, ipython role). [V]  
  Source: https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama3_1/MODEL_CARD.md ; https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama3_2/MODEL_CARD.md ; https://huggingface.co/api/models/meta-llama/Llama-3.1-8B-Instruct?expand%5B%5D=safetensors
- Estimated bf16 weights: Qwen2.5-7B 15.2 GB, with KV cache 56 KiB/token (2 x 28 layers x 4 KV heads x 128 dims x 2 B). OWLS 9B 18.6 GB (fp32 37.2 GB). OWLS 18B 35.3 GB (fp32 70.6 GB). Whisper-large-v3 3.1 GB, turbo 1.6 GB. OWSM-CTC v4 2.0 GB in bf16, 4.0 GB in fp32. The agent stack (Qwen-7B + OWSM-CTC v4 + Whisper-large-v3) needs about 22-26 GB, which is tight on 24 GB and fine on 40/48/80 GB. OWLS 9B plus Qwen-7B together need about 36-40 GB. OWLS 9B alone in bf16 needs about 20-21 GB and fits on 24 GB only if loaded on CPU first. [U]  
  Source: derived from https://huggingface.co/api/models/Qwen/Qwen2.5-7B-Instruct?expand%5B%5D=safetensors and https://huggingface.co/api/models/espnet/owls_9B_180K/tree/main?recursive=true
- The OWSM v4 recipe README describes an ESPnet vLLM fork. It runs AED OWSM checkpoints (v1-v4, validated in float32), supports only greedy decoding and sampling (no hybrid CTC/attention beam search or LM fusion), and rejects CTC-based OWSM. The README tells users to keep maxlenratio at its default of 0.0. The HF v4 card instead 'recommends maxlenratio=1.0 (default)'. [V]  
  Source: https://raw.githubusercontent.com/espnet/espnet/master/egs2/owsm_v4/s2t1/README.md ; https://huggingface.co/espnet/owsm_v4_medium_1B/raw/main/README.md
- The 'Web-Presentation' column in OWSM v4 Table 7 appears to be the leaderboard's TED-LIUM set (4.40 in the paper vs tedlium_wer 4.43 in the HF YAML). This is an inference from near-identical numbers. [U]  
  Source: https://arxiv.org/html/2506.00338 ; https://huggingface.co/espnet/owsm_ctc_v4_1B/raw/main/.eval_results/open_asr_leaderboard.yaml

## Implications for the plan

- Pin the ESPnet version at the start of the project (e.g. espnet==202611, which needs Python 3.12-3.13) and write code against the unified API in espnet2.bin.s2t_inference.Speech2Text. Use best_path() for the fast first pass, and __call__ with beam_size and nbest for N-best lists. Use decode_long() for long recordings. Older tutorials and cards that use Speech2TextGreedySearch or s2t_ctc_align still run but print deprecation warnings.
- Low-confidence span tool: OWSM-CTC v4 has no timestamps in decode_long. Get time spans from CTC segmentation (espnet2.bin.s2t_align.CTCSegmentation, 80 ms frames, BPE-level) or by forced alignment on the CTC log-probs. generate_interctc_outputs=True exposes intermediate-layer CTC hypotheses (layers 6/12/15/21) as a free uncertainty signal.
- Candidate-verification tool: score each candidate spelling by its CTC log-likelihood on the cached OWSM-CTC encoder output, and only compare scores relative to each other. CTCSegmentation confidence scores also work. One encoder pass serves many candidates.
- Bias-list tool: OWSM accepts a text_prev prompt. OWSM v3.1 medium and OWLS models of 1B and up already show zero-shot biasing gains with 100-word lists on the LibriSpeech biasing benchmark (Le et al. 2021), with published WER, U-WER and B-WER baselines to compare against. Whether OWSM-CTC v4 benefits from word-list prompts is not reported, so test it early. OWSM v4 medium (AED) is the safer prompt-biasing tool.
- 'Re-decode with a different LM weight' tool: OWSM-CTC v4 ships with no LM. ESPnet supports lm_train_config/lm_file and a KenLM ngram_file with ngram_weight in CTC prefix beam search, so you must train an n-gram on domain text or ConEC contexts yourself. Otherwise drop this tool.
- Larger-ASR baseline: OWLS 9B (9.31B params, Transformer AED, 40 ms frames) was trained on the 180K-h OWSM v3.2-era corpora with no YODAS, so it differs from OWSM-CTC v4 in both size and data. Say so in the write-up. owls_18B_360K is the closest in data but needs 80 GB. Precompute OWLS transcripts offline with greedy or small beams, because ESPnet AED beam search is not batched and is slow.
- Load OWLS 9B on CPU in bf16 and then move it to the GPU. The default device='cuda' path transiently needs about fp32 size plus checkpoint size (about 56 GB) and will OOM on 24/40/48 GB GPUs. It is simpler to run OWLS on an 80 GB node.
- Whisper tool: use openai/whisper-large-v3 (1.54B, 3.1 GB fp16) or large-v3-turbo (0.81B, 1.6 GB) through the transformers pipeline, with return_timestamps='word' for word timings and chunk_length_s=30 for long audio. Its errors complement OWSM's (AMI 16.0 vs 13.1 for OWSM-CTC v4; Earnings22 11.4 vs 13.9).
- Choice of evaluation sets: Earnings-21/22 do not appear in any OWSM or OWLS corpus list. AMI-IHM eval meetings (EN2002, ES2004, IS1009, TS3003) and the VoxPopuli test split are unseen but in-domain, since the train splits were used. Do not tune on AMI ihm_dev or SLUE-VoxPopuli dev, because those were OWSM validation data used for checkpoint selection. LibriSpeech test-clean/other (and their biasing lists) are unseen but in-domain because LibriSpeech 960h is in training. SPGISpeech (5k h of earnings-call audio) gives OWSM an in-domain advantage on Earnings-21.
- Score with the Whisper English text normalizer: OWSM v3.2 and later, OWLS and Whisper all output written-form text with case and punctuation, while OWSM v3.1 outputs are corpus-dependent. Report NE-specific metrics separately from WER.
- LLM: Qwen2.5-7B-Instruct (7.62B params, 15.2 GB in bf16, 32K native context, tool calling via the Hermes-style <tool_call> template) fits on 24 GB alone but is tight next to the ASR models. A single 40/48 GB GPU is comfortable for the whole agent stack. If you use vLLM, lower gpu_memory_utilization to leave room for the ASR models. On 24 GB, fallbacks are Whisper turbo plus bf16 OWSM-CTC, or Qwen2.5-3B (Qwen Research license). Request Llama access early because it is gated.

## Risks and caveats

- The ESPnet inference API was refactored in 2026: a unified Speech2Text with best_path and decode_long, and s2t_ctc_align renamed to s2t_align. espnet 202611 requires Python 3.12-3.13. Older Colabs and blog code use the deprecated classes. Pin one version for the whole project.
- ESPnet's default loader builds the model in fp32 on the target device before casting to the requested dtype. Loading OWLS 9B or 18B directly with device='cuda' needs about 56 GB or about 106 GB transiently, so load on CPU first. This is inferred from the code and not tested.
- ESPnet AED beam search (OWLS, OWSM v4 medium) is not batched and is slow. The OWSM v4 authors skipped AED models on the Open ASR Leaderboard for this reason. Budget compute for the OWLS 9B baseline, or use greedy decoding.
- Contamination and in-domain effects: the train splits of AMI-IHM, VoxPopuli, SPGISpeech (earnings calls), LibriSpeech 960h, TED-LIUM 3, Common Voice 13 and GigaSpeech are all in OWSM/OWLS training data. AMI ihm_dev and VoxPopuli dev, which is SLUE-VoxPopuli dev, were used as validation sets. The SLUE-VoxPopuli fine-tune set is a subset of training data. Evaluate only on the eval/test splits.
- YODAS (in OWSM v4, OWSM-CTC v4 and OWLS 18B-360K) is crawled from YouTube, so test audio re-uploaded there cannot be excluded. Earnings-21/22 being absent is verified only for the explicit corpus lists.
- Whisper's training data is undisclosed, so the Whisper baseline and the Whisper re-decoding tool may have seen AMI, VoxPopuli or Earnings audio.
- The OWLS 9B baseline differs from OWSM-CTC v4 in data as well as size (180K h of v3.2-era corpora, no YODAS, older Transformer architecture with 40 ms frames). Do not attribute differences to size alone.
- OWSM-CTC v4 ships with no LM, so the 'different LM weight' tool needs a user-trained ESPnet LM or a KenLM n-gram file. Zero-shot word-list biasing via text_prev is shown only for AED OWSM v3.1 and OWLS (models of 1B and up), not for OWSM-CTC. Small models get worse with bias prompts.
- Reported numbers disagree in a few places: Earnings22 13.89 vs 13.66, RTFx, maxlenratio advice, OWLS dataset naming, OWLS '0.5B' being about 0.65B, and '13 models' vs 12 HF checkpoints.
- Not verified in this session: Whisper-turbo and OWLS Open ASR Leaderboard numbers (the results dataset needs authentication), the internal Llama configs (gated), Whisper's 20 ms encoder frame rate and prompt_ids behaviour, vLLM's hermes tool parser for Qwen2.5, and whether SLUE-VoxPopuli test labels are public.
- Llama 3.1/3.2 are gated with manual approval, so request access early. Qwen2.5-3B-Instruct is under the Qwen Research license, unlike the Apache-2.0 1.5B and 7B models.
- All GPU memory figures are back-of-envelope estimates (weights plus KV cache plus about 1-3 GB overhead) and should be checked on the actual hardware.

## Details

# Model facts for the project: an LLM agent correcting named entities in OWSM-CTC v4 output (checked 2026-11-11)

Sources were downloaded and read in this session: the HF API and model cards, arXiv HTML, the ESPnet master branch via raw.githubusercontent.com, and the espnet-202611 wheel from PyPI (inspected as a zip, not executed). Items marked (unverified) or (derived) are estimates or come from memory.

---

## 0. Paper IDs (checked with export.arxiv.org)

| Paper | arXiv | Status / venue |
|---|---|---|
| OWSM v1/v2/v3: "Reproducing Whisper-Style Training ..." | 2309.13876 | ASRU 2023 |
| OWSM v3.1: "Better and Faster ... E-Branchformer" | 2401.16658 | INTERSPEECH 2024 |
| OWSM-CTC: "An Open Encoder-Only Speech Foundation Model ..." | 2402.12654 | ACL 2024 |
| OWSM v3.2: "On the Effects of Heterogeneous Data Sources ..." | 2406.09282 | INTERSPEECH 2024 |
| OWLS: "Scaling Laws for Multilingual Speech Recognition and Translation Models" (Chen, Tian, Peng, Yan, Yang, Watanabe) | **2502.10373** (v1 2025-02-14) | arXiv preprint (cards cite it as arXiv) |
| OWSM v4: "Improving OWSM via Data Scaling and Cleaning" | 2506.00338 | INTERSPEECH 2025 (the HF card says it won Best Student Paper) |
| SLUE (for SLUE-VoxPopuli) | 2111.10367 | - |

---

## 1. ASR models at a glance

| Model (HF id) | Params | Architecture | Encoder frame | Input | Training data | Output style |
|---|---|---|---|---|---|---|
| espnet/owsm_ctc_v4_1B | 1.01B (fp32 .pth 4.046 GB) | Encoder-only **CTC**. E-Branchformer with 27 blocks, d=1024, 16 heads, FFN/cgMLP 4096. Self-conditioned interCTC at layers 6, 12, 15 and 21 (the first three are ASR-only). Prompt encoder: 4-layer Transformer, 512-d, 8 heads, cross-attended every 3rd layer | **80 ms** (conv2d8) | 128 mel bins, 30 s window | 320k h: OWSM v3.2 data plus 166k h cleaned YODAS (290k ASR + 30k ST), about 700k steps (about 3 epochs), 4.1k H100 GPU-hours | Written form, cased and punctuated (v3.2 targets have restored punctuation and case, plus YODAS captions) |
| espnet/owsm_v4_medium_1B | 1.02B | AED: E-Branchformer encoder (18 layers, d=1024) + Transformer decoder (18 layers). Hybrid CTC weight 0.3 in training | 80 ms | 128 mel bins | Same 320k h ('train_3.2_and_yodas0.10') | Written form. Utterance-level timestamps available |
| espnet/owsm_v4_small_370M | 370M | AED, e9/d9, d=768 | 80 ms | 128 mel bins | same | same |
| espnet/owsm_v4_base_102M | 102M | AED, e6/d6, d=384 | 80 ms | 128 mel bins | same | same |
| espnet/owsm_v3.1_ebf (reference) | 1.02B | AED, E-Branchformer | 40 ms (4x) | 80 mel bins | 180k h (OWSM v3 data minus WSJ) | Corpus-dependent (AMI and VoxForge lowercased) |
| espnet/owsm_ctc_v3.1_1B / owsm_ctc_v3.2_ft_1B | 1.01B | CTC (same family) | 80 ms | 80 mel bins | v3.1 data / fine-tuned on v3.2 | - |
| OWLS (espnet/owls_*) | 0.25B-17.64B | **Transformer AED**, hybrid CTC/attention (0.3), sinusoidal positions | **40 ms** (4x conv) | 80 mel bins, 30 s | 180K h of OWSM v3.2-style corpora (+180K h YODAS for the 360K model) | Written form (punctuation and case restored) |
| openai/whisper-large-v3 | 1,543,490,560 (F16 safetensors; card says 1550M) | AED Transformer (32 encoder + 32 decoder layers) | 20 ms (unverified) | 128 mel bins | 1M h weakly labeled + 4M h pseudo-labeled | Cased and punctuated |
| openai/whisper-large-v3-turbo | 808,878,080 | large-v3 with the decoder pruned from 32 to 4 layers, then fine-tuned | 20 ms (unverified) | 128 mel bins | - | Cased and punctuated |

Licenses: OWSM and OWLS are CC-BY-4.0. The owls_1b_11k, 22K, 45k and 90k repos have only a usage-snippet card with no license metadata. Whisper large-v3 is Apache-2.0 and turbo is MIT.

The OWSM-CTC v4 config has `preprocessor_conf.text_prev_apply_prob: 0.5`, so it was trained to use a previous-text prompt half the time. Its `ctc_asr_only` setting is [true, true, true, false, false].

---

## 2. English WERs (citable)

### 2a. HF Open ASR Leaderboard, from OWSM v4 paper Table 7
Greedy decoding. RTFx measured on an H100 96GB. The paper labels one column "Web-Presentation"; it appears to be TED-LIUM.

| Model | Arch | Size | Avg | RTFx | AMI | Earnings22 | GigaSpeech | LS-clean | LS-other | SPGI | Web-Pres (TED-LIUM?) | VoxPopuli |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Whisper-medium.en | AED | 0.8B | 8.06 | 289.64 | 16.66 | 12.42 | 11.11 | 2.89 | 5.85 | 3.36 | 4.13 | 8.04 |
| Whisper-large-v3 | AED | 1.6B | 7.47 | 235.61 | 16.00 | 11.39 | 10.10 | 2.01 | 3.92 | 2.95 | 3.84 | 9.51 |
| Canary-1B | AED | 1.0B | 6.48 | 287.62 | 13.66 | 12.19 | 10.12 | 1.47 | 2.96 | 2.06 | 3.59 | 5.81 |
| Parakeet-CTC-1.1B | CTC | 1.1B | 7.40 | 3007.88 | 15.66 | 13.77 | 10.28 | 1.86 | 3.50 | 4.02 | 3.54 | 6.55 |
| OWSM-CTC v3.1 | CTC | 1.0B | 8.12 | 853.44 | 15.66 | 13.73 | 11.89 | 2.36 | 5.12 | 2.87 | 4.97 | 8.36 |
| OWSM-CTC v3.2 | CTC | 1.0B | 8.24 | 841.12 | 16.71 | 13.50 | 11.78 | 2.61 | 5.32 | 2.73 | 5.35 | 7.95 |
| **OWSM-CTC v4** | CTC | 1.0B | **7.44** | 791.18 | **13.09** | 13.89 | 10.83 | 2.56 | 4.86 | 2.56 | 4.40 | 7.34 |

The paper did not run the AED OWSM models (v4 medium etc.) on this leaderboard. In its words: "ESPnet does not support batched beam search, leading to very slow inference for AED models."

The HF eval YAML for owsm_ctc_v4_1B (dated 2025-01-16) gives slightly different numbers: mean 7.42, RTFx 453.97, AMI 13.1, **Earnings22 13.66**, GigaSpeech 10.83, LS 2.59/4.89, SPGI 2.55, TED-LIUM 4.43, VoxPopuli 7.35.

I could not get Whisper-turbo or OWLS leaderboard rows. The leaderboard results dataset `hf-audio/open-asr-leaderboard-results` needs authentication.

### 2b. Other OWSM English numbers
- **OWSM v4 paper, Table 5 (long-form web presentations, WER) and LID accuracy on FLEURS:**
  - OWSM-CTC v4: 3.3 WER, 93.6% LID.
  - Whisper-large-v3: 3.4 WER, 58.9% LID.
  - OWSM v4 medium: 4.3 WER (3.6 with beam 5), 95.6% LID.
  - v4 small 4.6, v4 base 5.5, v3.1 medium 5.7, OWSM-CTC v3.1 5.2.
- **MLS-English (Table 6):**
  - Whisper-large-v3 5.1; OWSM v4 medium 6.4 (5.9 with beam 5); OWSM-CTC v4 6.4.
  - Total decoding speed relative to Whisper-large-v3: OWSM-CTC v4 25.1x faster, v4 medium 1.1x, v4 medium with beam 5 0.2x.
- **FLEURS-eng WER:** OWSM-CTC v4 6.37, v3.2 7.06, v3.1 8.24.
- **OWSM v3.1 paper, Table 2** (greedy, Whisper normalizer). Columns: Whisper base/small/medium | OWSM v3 | v3.1 base/small/medium/low-restriction.
  - LS clean: 5.1/3.3/2.8 | 2.7 | 3.6/2.5/**2.4**/2.1
  - LS other: 12.0/7.7/6.5 | 6.0 | 9.1/5.8/**5.0**/5.2
  - TEDLIUM: 6.3/4.6/5.1 | 4.8 | 7.8/5.0/**5.1**/9.2
  - VoxPopuli: 10.2/8.5/7.6 | 9.2 | 12.0/9.1/**8.4**/13.8
  - SWBD: 25.7/22.2/19.4 | 17.2 | 22.9/17.4/**16.3**/31.5
  - CV: 25.2/15.7/11.9 | 14.5 | 21.5/14.3/**12.6**/12.3
  - WSJ: 5.0/4.3/2.9 | 13.4 | 5.3/3.8/**3.5**/4.9
- **OWSM-CTC v3.1** (OWSM-CTC paper, Table 3): CV 12.1, FLEURS 9.9, LS 2.4/5.2, MLS 7.3, SWBD 16.9, TEDLIUM 4.9, VoxPopuli 8.6, WSJ 4.2, average 7.9.
- **OWSM-CTC prompt effect** (Table 8, greedy decoding with the previous sentence as prompt; v3.1-era model):
  - GigaSpeech 11.80 -> 11.23
  - LS-clean 2.42 -> 2.38
  - LS-other 5.22 -> 5.10
  - SWBD 16.92 -> 16.70
  - TEDLIUM 4.95 -> 4.55

### 2c. OWLS
- **Six-domain English average** (AMI, LibriSpeech, SPGI, TED-LIUM, VoxPopuli, GigaSpeech): 12.1 for 0.25B down to 6.3 for 9B. The per-domain numbers are only shown in Figure 4.
- **Table 1, LS test-clean:**
  - Canary 1.5, Whisper(-large-v3) 2.0
  - OWLS 1B 2.3, 9B 1.9, 18B 2.0, 18B-v2 (360K) 2.0
- **Table 2, LS test-other at matched compute:** 9B greedy 4.52; 4B beam 2 4.52; 2B beam 4 4.69; 0.25B beam 10 8.33.

### 2d. Zero-shot contextual biasing with a text prompt
Setup: LibriSpeech biasing lists of Le et al. 2021, a 100-word prompt, greedy decoding, no normalizer. Each row gives WER / U-WER / B-WER.

| Model | test-clean | test-clean + bias | test-other | test-other + bias |
|---|---|---|---|---|
| OWSM v3.1 base | 3.88 / 2.45 / 15.47 | 4.37 / 3.09 / 14.79 | 9.48 / 6.89 / 32.17 | 12.49 / 10.45 / 30.36 |
| OWSM v3.1 small | 2.68 / 1.63 / 11.27 | 2.58 / 1.75 / 9.32 | 6.16 / 4.21 / 23.27 | 5.89 / 4.48 / 18.34 |
| OWSM v3.1 medium | 2.59 / 1.61 / 10.61 | 2.24 / 1.62 / 7.31 | 5.31 / 3.52 / 21.12 | 5.03 / 3.86 / 15.35 |
| OWLS 0.25B | 4.05 / 2.76 / 15.08 | 97.73 / 98.41 / 91.84 | 9.62 / 7.33 / 30.82 | 98.88 / 99.47 / 93.49 |
| OWLS 0.5B | 2.65 / 1.77 / 10.22 | 2.40 / 1.83 / 7.24 | 6.61 / 4.85 / 22.97 | 6.09 / 4.94 / 16.83 |
| OWLS 1B | 2.30 / 1.50 / 9.14 | 2.04 / 1.54 / 6.31 | 5.59 / 4.02 / 20.25 | 5.19 / 4.19 / 14.50 |
| OWLS 2B | 2.18 / 1.44 / 8.44 | 1.98 / 1.50 / 5.98 | 5.18 / 3.73 / 18.7 | 4.63 / 3.70 / 13.23 |
| OWLS 4B | 2.03 / 1.37 / 7.60 | 2.02 / 1.68 / 4.89 | 4.65 / 3.33 / 16.90 | 5.13 / 4.47 / 11.32 |
| OWLS 9B | 1.89 / 1.25 / 7.39 | 1.72 / 1.29 / 5.32 | 4.52 / 2.97 / 18.93 | 4.47 / 3.67 / 11.93 |

Biasing results for OWSM-CTC are not reported anywhere I found.

---

## 3. Inference APIs

### 3a. ESPnet (PyPI `espnet` 202611, released 2026-10-23, `Requires-Python >=3.12,<3.14`)
I inspected the wheel. `espnet2/bin/s2t_inference.py` has a single **`Speech2Text`** class that detects whether a checkpoint is CTC-only (`model: espnet_ctc`) or AED.

- `Speech2Text.from_pretrained(tag, device=..., dtype='float32', beam_size=5, ctc_weight=0.0, lm_weight=0.0, ngram_weight=0.0, ngram_file=None, ngram_scorer='full', lm_train_config=None, lm_file=None, nbest=1, maxlenratio=0.0, predict_time=False, generate_interctc_outputs=False, lang_sym='<eng>', task_sym='<asr>', use_flash_attn=False, partial_ar=False, ...)`
- `best_path(speech, text_prev='<na>', lang_sym, task_sym)` does CTC argmax decoding with repeats collapsed and no search. It ignores beam, LM and n-gram settings.
- `__call__(speech, text_prev=None, ...)` runs a search.
  - AED checkpoints: attention search (`ctc_weight=0`), hybrid (`0<ctc_weight<1`) or CTC-only search (`ctc_weight=1`), optionally with an LM or n-gram.
  - CTC-only checkpoints: a CTC prefix beam search, which the code warns is "far slower".
  - Returns an N-best list of `(text, token, token_int, text_nospecial, hyp)`.
- `batch_decode(...)` accepts `text_prev`. `decode_window(...)` also exists.
- `decode_long(speech, batch_size=1, context_len_in_secs=None, condition_on_prev_text=False, init_text=None, ...)` returns `[(start, end, text)]`.
  - AED models: decoded segment by segment using timestamps.
  - CTC-only models: buffered overlapping decoding that returns **one segment with no timestamps**.
- How `text_prev` is used: a CTC-only model takes the prompt as an **encoder input** (through the prompt encoder). An AED model gets it as a decoder prefix `<sop> prompt <lang><task>...`.
- Deprecated forwarders, which still work but warn:
  - `espnet2.bin.s2t_inference_ctc.Speech2TextGreedySearch` (its `__call__` maps to `best_path`, and `decode_long_batched_buffered` maps to `decode_long`).
  - `espnet2.bin.s2t_ctc_align.CTCSegmentation`, which now forwards to `espnet2.bin.s2t_align.CTCSegmentation`.
- An `lm_weight` above 0 needs an ESPnet LM (`lm_train_config` plus `lm_file`). n-gram scoring uses `NgramFullScorer`/`NgramPartScorer` with a KenLM `ngram_file`. **No LM ships with OWSM-CTC v4.**

OWSM-CTC v4 card, short-form usage:
```python
from espnet2.bin.s2t_inference import Speech2Text
s2t = Speech2Text.from_pretrained("espnet/owsm_ctc_v4_1B", device="cuda",
                                  generate_interctc_outputs=False, lang_sym='<eng>', task_sym='<asr>')
speech = librosa.util.fix_length(librosa.load("x.wav", sr=16000)[0], size=16000*30)
res = s2t.best_path(speech)[0]            # greedy CTC
# s2t(speech) -> CTC prefix beam search (beam_size, lm_weight, ...)
segments = s2t.decode_long("audio.wav", batch_size=16, context_len_in_secs=4)  # long-form
```

CTC forced alignment, as on the card. It still uses the deprecated import path; the new path is `espnet2.bin.s2t_align`.
```python
from espnet2.bin.s2t_ctc_align import CTCSegmentation
from espnet_model_zoo.downloader import ModelDownloader
downloaded = ModelDownloader().download_and_unpack("espnet/owsm_ctc_v4_1B")
aligner = CTCSegmentation(**downloaded, fs=16000, ngpu=1, batch_size=32, kaldi_style_text=True,
                          time_stamps="auto", lang_sym="<eng>", task_sym="<asr>", context_len_in_secs=2)
segments = aligner(speech, "utt1 THE SALE OF THE HOTELS\nutt2 IS PART OF HOLIDAY'S STRATEGY")
```
To get word-level spans, put one word or phrase on each line. Each output segment comes with a confidence score.

The time resolution is 80 ms for OWSM v4 and OWSM-CTC, and 40 ms for OWLS and OWSM v3.1 AED. Units are 50k BPE tokens.

Untested sketch for scoring candidates (relative CTC log-likelihood on one cached encoder pass):
```python
enc, _ = s2t._encode(x[None], "<na>", None, None)  # private helper in espnet 202611
logp = s2t.s2t_model.ctc.log_softmax(enc)            # (1,T,V)
def nll(text):
    ids = s2t.converter.tokens2ids(s2t.tokenizer.text2tokens(text))
    return torch.nn.functional.ctc_loss(logp.transpose(0,1).float(), torch.tensor([ids]),
        torch.tensor([logp.size(1)]), torch.tensor([len(ids)]), blank=s2t.s2t_model.blank_id, reduction='sum')
```
Only compare candidates within the same utterance, and watch for special tokens.

OWSM v4 AED card usage:
```python
s2t = Speech2Text.from_pretrained(model_tag="espnet/owsm_v4_medium_1B", lang_sym="<eng>", task_sym="<asr>", beam_size=5)
text, token, token_int, text_nospecial, hyp = s2t(speech)[0]   # 30 s window
```
The OWLS cards use the same pattern: `Speech2Text.from_pretrained("espnet/owls_9B_180K")`. The defaults are beam_size=5 and ctc_weight=0.

maxlenratio advice conflicts between sources. The HF v4 card says "recommend maxlenratio=1.0 (default)". The recipe README says to keep the default **0.0**, avoid values like 0.5, and notes that 0.0 gives the same maximum length as 1.0 and enables end detection.

Other inference paths:
- vLLM: the ESPnet fork (espnet/vllm) runs only AED OWSM. It does greedy decoding or sampling, has no hybrid CTC/attention beam search or LM fusion, and was validated in float32. It rejects CTC OWSM.
- GGUF builds (audio.cpp) exist for owsm-ctc-v4-1b and owsm-v4-*.

### 3b. Whisper (transformers)
The card shows `pipe(sample, return_timestamps=True)` for sentence-level timestamps and `return_timestamps="word"` for word-level ones. Long-form audio goes through the sequential algorithm (the default) or the chunked one (`chunk_length_s=30`). Generation kwargs on the card include `num_beams`, `condition_on_prev_tokens` and `return_timestamps`. Prompting via `prompt_ids` exists in transformers (unverified in this session).

---

## 4. Overlap between training data and evaluation sets

Sources: ESPnet egs2/owsm_v1/s2t1/local/data.sh (shared by v2/v3 via symlink), the owsm_v3 prepare_*.sh scripts, and the paper tables. OWSM v3.1 uses v3's data minus WSJ, lowercasing AMI and VoxForge. v3.2 is a filtered, LLM-normalized version of v3.1. OWSM v4 and OWSM-CTC v4 use v3.2 data plus cleaned YODAS. OWLS uses the same 25 corpora (180K h), and the 18B-360K model adds 180K h of YODAS.

| Eval corpus | In OWSM / OWLS training? | Details |
|---|---|---|
| **AMI** | **Yes, IHM train** | Built from the egs2/ami/asr1 recipe with `mic=ihm`. Train = `data/ami/ihm_train_whisper`; validation = `ihm_dev_whisper`. ihm_eval is prepared but not in the training list. Split files: 137 train, 18 dev and 16 eval meetings. **Eval:** EN2002a-d, ES2004a-d, IS1009a-d, TS3003a-d. **Dev:** ES2011a-d, IB4001-4004, IB4010, IB4011, IS1008a-d, TS3004a-d. SDM/MDM channels are not used. Volume: 141 h in the v3.2 table, 100 h in the OWLS table. |
| **VoxPopuli** | **Yes, official ASR train split** for 16 languages including en | From `asr_{lang}.tsv.gz` rows with `split=='train'`. The dev split is the validation set. test is not in the training lists. ASR volume is 1,702 h (v3.2 table). |
| **SLUE-VoxPopuli** | Fine-tune set: yes. Dev: validation only. Test: no | SLUE keeps the canonical VoxPopuli English dev and test splits. Its fine-tune set (5,000 utts, 14.5 h) is sampled from the official train split. |
| **SPGISpeech** | **Yes, train** (val used for validation) | About 5,000 h of earnings calls, so Earnings-21/22 are in-domain for OWSM. |
| **Earnings-21 / Earnings-22** | **Not in any OWSM v1-v3 or OWLS corpus list** | YODAS, which is in v4 and OWLS-360K, is crawled from YouTube, so re-uploads cannot be ruled out (unverified, probably rare). |
| **LibriSpeech** | **Yes, 960 h train** (dev-clean/dev-other for validation) | test-clean/test-other are not in training. |
| **TED-LIUM 3** | **Yes, train** (dev for validation) | The test set (11 talks) is not in training. MuST-C, which is also TED audio, is in training too. |
| **Common Voice** | **Yes, CV 13.0** (`cv-corpus-13.0-2023-03-09`) train for about 100+ languages including en; dev used for validation | - |
| GigaSpeech | Yes, XL subset | DEV is used for validation. |
| Fisher/SWBD, WSJ | SWBD/Fisher yes. WSJ was in v3 and dropped in v3.1 | - |

Whisper's training data is undisclosed (5M h), so overlap with any of these sets cannot be ruled out.

---

## 5. All OWLS checkpoints (HF)

| Repo (created) | Total params (card) | Enc/dec layers, d, heads | Data | .pth size (2 bytes/param) |
|---|---|---|---|---|
| espnet/owls_025B_180K (2025-02-25) | 0.25B | 8, 768, 16 | 180K | 0.528 GB |
| espnet/owls_05B_180K (2025-02-25) | "0.5B" (about 0.65B by config and file size) | 16, 1024, 16 | 180K | 1.307 GB |
| espnet/owls_1B_180K (2025-02-25) | 1.12B | 32, 1024, 16 | 180K | 2.248 GB |
| espnet/owls_2B_180K (2025-02-25) | 2.30B | 16, 2048, 64 | 180K | 4.610 GB |
| espnet/owls_4B_180K (2025-02-14) | 4.66B | 36, 2048, 64 | 180K | 9.311 GB |
| espnet/owls_9B_180K (2025-02-14) | **9.31B** | 39, 2816, 64 (FFN 11264) | 180K | 18.616 GB |
| espnet/owls_18B_180K (2025-03-07) | 17.64B | 64, 3072, 64 | 180K | 35.287 GB |
| espnet/owls_18B_360K (2025-05-03) | "18B" (same config) | 64, 3072, 64 | 360K (180K + 180K YODAS) | 35.287 GB (ave 10-best, 75 epochs x 15k iterations) |
| espnet/owls_1b_11k, _22K, _45k, _90k (2025-06-12) | 1B config (2.248 GB) | 32, 1024, 16 | uniform 6.25 / 12.5 / 25 / 50% subsets of the 180K set | 2.248 GB each |
| *_intermediates repos (025B, 05B, 1B, 2B, 4B, 9B, 18b_360K) | training checkpoints | - | - | - |

Shared settings: 80 mel bins, 4x conv subsampling (40 ms), 50k BPE, hybrid CTC weight 0.3, 675K steps at batch 256, bf16, FlashAttention-2, DeepSpeed ZeRO-2, trained on A100/H100/GH200 GPUs.

---

## 6. LLMs

| Model | Params (HF safetensors) | Layers / query heads / KV heads / hidden | Context | Tool calling | License | KV cache per token (bf16) |
|---|---|---|---|---|---|---|
| Qwen2.5-1.5B-Instruct | 1,543,714,304 | 28 / 12 / 2 / 1536 | 32,768 (generation 8,192) | Yes (`<tools>`, `<tool_call>` Hermes-style template) | Apache-2.0 | 28 KiB |
| Qwen2.5-3B-Instruct | 3,085,938,688 | 36 / 16 / 2 / 2048 | 32,768 | Yes | **Qwen Research** | 36 KiB |
| **Qwen2.5-7B-Instruct** | **7,615,616,512** (card: 7.61B, 6.53B excluding embeddings) | 28 / 28 / 4 / 3584 | config 32,768; card claims 131,072 with YaRN factor 4; generation 8,192 | Yes | Apache-2.0 | 56 KiB (0.47 GB at 8k tokens, 1.9 GB at 32k) |
| Llama-3.1-8B-Instruct (gated, manual approval) | 8,030,261,248 | 32 / 32 / 8 (unverified; config is gated) | 128k | Yes (template has `custom_tools` and the ipython role). BFCL 76.1 | Llama 3.1 | about 128 KiB (unverified) |
| Llama-3.2-3B-Instruct (gated) | 3,212,749,824 (3.21B) | 28 / 24 / 8 (unverified) | 128k | Yes. BFCL V2 67.0 | Llama 3.2 | about 112 KiB (unverified) |

vLLM serves Qwen2.5 tool calls with the `hermes` parser, per the Qwen docs (unverified here).

---

## 7. GPU memory (derived estimates)

Weights only:
- bf16: OWSM-CTC v4 2.0 GB, OWSM v4 medium 2.0 GB, Whisper-large-v3 3.1 GB (fp16), turbo 1.6 GB, OWLS 4B 9.3 GB, **OWLS 9B 18.6 GB**, OWLS 18B 35.3 GB, Qwen2.5-7B 15.2 GB, Qwen2.5-3B 6.2 GB, Llama-3.1-8B 16.1 GB.
- fp32: OWSM-CTC v4 4.0 GB, OWLS 9B 37.2 GB, OWLS 18B 70.6 GB.

Runtime overhead:
- OWLS 9B decoder self-attention cache: about 0.44 MB per token per hypothesis. Encoder activations for a 30 s window are tens of MB.
- So OWLS 9B in bf16 needs about **19.5-21.5 GB** at 30 s with beam 1-5. Add about 0.5-1 GB of CUDA context per process.

**ESPnet loading gotcha.** `build_model_from_file` builds the model in fp32 on `device` and loads the half-precision checkpoint onto `device`, and only then is it cast to `dtype`. With device='cuda' the transient peak is about **56 GB for OWLS 9B** and about **106 GB for OWLS 18B**. Workaround (untested): load with device='cpu' and dtype='bfloat16', then move to the GPU. Building in fp32 on CPU needs about 56 GB of host RAM.

| Workload | 24 GB | 40 GB | 48 GB | 80 GB |
|---|---|---|---|---|
| Qwen2.5-7B bf16 alone (HF, 16k context or less), about 16.5-18 GB | Yes | Yes | Yes | Yes |
| Agent stack: Qwen-7B bf16 + OWSM-CTC v4 + Whisper-large-v3, about 22-26 GB | Tight. Use bf16 OWSM, turbo, short context, no vLLM pre-allocation, or Qwen-3B / 4-bit 7B | Yes | Yes (comfortable) | Yes |
| OWLS 9B bf16 inference, about 20-21 GB | Only with CPU-first loading | Yes (CPU-first loading) | Yes (CPU-first loading) | Yes (the default loader works) |
| OWLS 9B fp32, about 38-40 GB | No | Borderline | Yes | Yes |
| OWLS 9B bf16 + Qwen-7B bf16 at the same time, about 36-40 GB | No | Borderline | Yes | Yes |
| OWLS 18B bf16, about 36-38 GB | No | Borderline | Yes (CPU-first loading) | Yes |
| OWLS 18B fp32, about 72 GB | No | No | No | Yes (the card recommends 80 GB or more) |

Recommendation: run the OWLS 9B baseline as a separate offline job and cache its transcripts.

---

## 8. Discrepancies and open items
- Earnings22 for OWSM-CTC v4 is 13.89 in the paper and 13.66 in the HF YAML. RTFx is 791 on an H100 in the paper and 454 in the leaderboard YAML.
- The paper's "Web-Presentation" column is probably TED-LIUM (4.40 vs 4.43).
- OWLS dataset naming: the cards say `owsm_v3.1`, while the paper says "OWSM v3.2 dataset, 180K h". The corpora are the same; the v3.2-style normalization restores case and punctuation.
- OWLS sizes: "0.5B" is about 0.65B by config. The paper says "13 models" but HF has 12 main checkpoints.
- maxlenratio advice differs between the card (1.0) and the recipe README (0.0).
- The OWSM-CTC v4 card was modified on 2026-11-06, and the ESPnet API changed in 2026. Many older blog posts and Colabs use the deprecated classes.
- I could not verify: Whisper-turbo and OWLS leaderboard rows (the results dataset is private), the Llama configs (gated), whether SLUE-VoxPopuli test labels are public, and whether YODAS overlaps the evaluation audio.

