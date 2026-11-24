# Audio environment and model downloads

| Field | Value |
|---|---|
| Step | `20261124-2026_A_audio-env` |
| Track | A |
| Status | done |
| Saved | 2026-11-24 20:26 UTC |
| Code | `481ed7d` |
| Runs | none |

## What was done

Created the `audio` virtual environment with uv (Python 3.12.16, managed by uv under `/opt/p10/python`) and installed the
CLAUDE.md package set, then downloaded the four models of the plan into the shared Hugging Face cache
(`HF_HOME=/opt/p10/models/hf`), so that every clone and session reuses one copy. Whisper and bge were downloaded without
their duplicate weight formats (`*.bin`, flax, fp32 shards, onnx). The `pip freeze` is in `envs/audio.txt`.

## How to reproduce

```bash
echo $UV_PYTHON_INSTALL_DIR            # /opt/p10/python
uv python install 3.12
uv venv --python 3.12 --python-preference only-managed /opt/p10/venvs/audio
VIRTUAL_ENV=/opt/p10/venvs/audio uv pip install "espnet==202611" "torch==2.14.*" "torchaudio==2.11.*" transformers \
  whisper-normalizer jiwer rapidfuzz jellyfish sentence-transformers pypdf fastapi uvicorn soundfile librosa pyyaml datasets
readlink -f /opt/p10/venvs/audio/bin/python  # /opt/p10/python/cpython-3.12.16-linux-x86_64-gnu/bin/python3.12
VIRTUAL_ENV=/opt/p10/venvs/audio uv pip freeze > envs/audio.txt
HF=/opt/p10/venvs/audio/bin/hf               # with HF_TOKEN from .env
$HF download espnet/owsm_ctc_v4_1B
$HF download openai/whisper-large-v3 --exclude '*.bin' --exclude '*.msgpack' --exclude '*fp32*' --exclude '*.h5' --exclude '*.onnx'
$HF download BAAI/bge-small-en-v1.5 --exclude '*.bin' --exclude 'onnx/*'
$HF download Qwen/Qwen2.5-7B-Instruct
```

## Results

No scores. Installed: espnet 202611, torch 2.14.1+cu130 (CUDA available on the L40S), torchaudio 2.11.1, transformers 5.24.1,
huggingface-hub 2.4.0, sentence-transformers 6.3.0, whisper-normalizer 1.0.1 (116 packages in all).
Model snapshots: `espnet/owsm_ctc_v4_1B` 3.8 GB, `openai/whisper-large-v3` 2.9 GB, `Qwen/Qwen2.5-7B-Instruct` 15 GB,
`BAAI/bge-small-en-v1.5` 129 MB; 21 GB in `/opt/p10/models/hf`.

## Cost

About 5 minutes wall time (install 12 s, downloads about 4 min); no GPU use; no API cost.

## Problems and fixes

None. The torchaudio wheel is tagged `+cu132` next to torch `+cu130`; `torchaudio.functional.forced_align` imports fine, and the front-end test will show whether it runs.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_A_audio-env.log` | `exp/worklogs/20261124_A_audio-env.log` | 6 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Earnings-21 and ConEC data (step `e21-data`). The `hf` CLI is `/opt/p10/venvs/audio/bin/hf`; the `llm` env is still to be built (task 7).
