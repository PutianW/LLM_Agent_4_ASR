# llm environment and the vLLM service

| Field | Value |
|---|---|
| Step | `20261124-2105_A_llm-env-vllm` |
| Track | A |
| Status | done |
| Saved | 2026-11-24 21:05 UTC |
| Code | `f8dfc81` |
| Runs | none |

## What was done

Built the `llm` virtual environment with uv (Python 3.12.16 under `/opt/p10/python`, like the audio env) with
vllm 0.33.0, openai, google-genai and python-dotenv, saved its freeze to `envs/llm.txt`, and started the shared vLLM
server for Qwen2.5-7B-Instruct in the tmux session `services` with the CLAUDE.md command (48 GB flags). The first start
crashed: vLLM's sampler calls FlashInfer's top-k/top-p kernel, which is JIT-compiled with nvcc, and this AMI has the
NVIDIA driver but no CUDA toolkit. Restarted with `VLLM_USE_FLASHINFER_SAMPLER=0` (PyTorch-native sampler); attention
uses the prebuilt FLASH_ATTN backend either way.

## How to reproduce

```bash
uv venv --python 3.12 --python-preference only-managed /opt/p10/venvs/llm
VIRTUAL_ENV=/opt/p10/venvs/llm uv pip install 'vllm==0.33.0' openai google-genai python-dotenv
readlink -f /opt/p10/venvs/llm/bin/python   # /opt/p10/python/cpython-3.12.16-linux-x86_64-gnu/bin/python3.12
VIRTUAL_ENV=/opt/p10/venvs/llm uv pip freeze > envs/llm.txt
mkdir -p /opt/p10/exp/services
# in tmux session `services`, window vllm:
export HF_HOME=/opt/p10/models/hf HF_HUB_OFFLINE=1 VLLM_USE_FLASHINFER_SAMPLER=0
source /opt/p10/venvs/llm/bin/activate
vllm serve Qwen/Qwen2.5-7B-Instruct --enable-auto-tool-choice --tool-call-parser hermes --gpu-memory-utilization 0.5 \
  --max-model-len 16384 --host 127.0.0.1 --port 8000 2>&1 | tee -a /opt/p10/exp/services/vllm.log
curl -s 127.0.0.1:8000/v1/models
```

## Results

No scores. Installed: vllm 0.33.0, torch 2.14.0 (CUDA 13.0), transformers 5.20.2 (< 5.21 as required), openai
3.59.0, google-genai 3.6.1, python-dotenv 1.2.4, flashinfer-python 0.7.2.post1 (205 packages).
Server: `/v1/models` serves `Qwen/Qwen2.5-7B-Instruct`, max_model_len 16384. Smoke tests: a chat completion (0.22 s),
a hermes tool call (`lookup_terms` with integer span arguments, 0.9 s) and a JSON-schema structured output (valid JSON,
2.0 s). The service log holds no prompt text (request logging is off by default in this version).

## Cost

Install 30 s; server start about 1.5 min (model load and CUDA-graph capture); it holds 50% of the GPU (23 GB) while up. No API cost.

## Problems and fixes

First start: `RuntimeError: Could not find nvcc and default cuda_home='/usr/local/cuda' doesn't exist` from
`flashinfer.sampling` (JIT build). Fixed by `VLLM_USE_FLASHINFER_SAMPLER=0`, no sudo needed. The CLAUDE.md vLLM
command should carry that variable on this AMI (or the CUDA toolkit could be installed with sudo, or
`vllm download-kernels` run); I have not edited CLAUDE.md.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_A_llm-env.log` | `exp/worklogs/20261124_A_llm-env.log` | 8 KB | - |
| `logs/vllm.log` | `/opt/p10/exp/services/vllm.log` | 53 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

Restart vLLM with `VLLM_USE_FLASHINFER_SAMPLER=0` exported. The model's answers can be inconsistent with the JSON
contract (the smoke test returned `abstain: true` together with an edit), so the harness must treat `abstain` as
final (agent/schema.validate does). Next: the tool server (`asr/server.py`) and the agent.
