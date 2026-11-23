@README.md

# Operating instructions for Claude Code on the AWS instance

README.md (imported above) is the plan: what to build, and in which order. This file says how to work on the instance. If the two conflict, the README's scope and timeline win, and you tell the user.

## At the start of every session

1. Find out what is done.
   - Run `git pull --rebase --autostash`.
   - Read `git log --oneline -15` and the README timeline.
2. Check the machine.
   - Run `nvidia-smi`, `df -h /opt/p10` and `tmux ls` (it lists only your own Linux user's sessions).
   - Check that the shared services answer: `curl -s 127.0.0.1:8000/v1/models` and `curl -s 127.0.0.1:8100/health`.
3. Work on the first unfinished core item of today's row in the README timeline that belongs to your role, A or B (README, Who does what: match it against `git config user.name`, or ask the user). Start stretch goals only after every core item of the day runs end to end.
4. Ask the user first before:
   - anything that needs sudo or a new secret;
   - deleting data;
   - spending beyond the README budget;
   - changing the plan.

   Do not ask about routine coding or running steps.

## Machine layout

- **Users and clones:** each member has their own Linux user and their own clone of this repo.
- **Shared storage:** shared, git-ignored data lives in `/opt/p10/`. In each clone, `data`, `cache`, `models` and `exp` are symlinks to `/opt/p10/{data,cache,models,exp}`.
- **Virtual environments:** they live outside the repo, in `/opt/p10/venvs/audio` and `/opt/p10/venvs/llm` (uv, Python 3.12).
  - uv keeps their Python in `/opt/p10/python` (`UV_PYTHON_INSTALL_DIR`, set in both members' `~/.bashrc`), never in a home folder, which the other user cannot read. `readlink -f /opt/p10/venvs/*/bin/python` must point there.
  - A creates them. Either member may add a package after telling the other, and then updates `envs/*.txt`.
- **Secrets:** they are in the clone's `.env` (`HF_TOKEN`, `GEMINI_API_KEY`). Never print, log or commit them. Search the clone with the Grep tool, never with `grep -r`: a recursive grep prints `.env` lines into the transcript.
- **Model cache:** downloads go to one shared Hugging Face cache, `HF_HOME=/opt/p10/models/hf` (also set in `.env`), so each model is downloaded once for both users.
- **Shared services:** both sessions use one vLLM server and one tool server, bound to 127.0.0.1.
  - A starts and restarts them, in A's own tmux session `services`. A tmux session belongs to one Linux user: B cannot see, attach to or stop it, or the processes in it.
  - Each server appends its console output to a shared log: end its command with `2>&1 | tee -a /opt/p10/exp/services/<name>.log`, where `<name>` is `tool` or `vllm` (create the folder first).
  - Check them with the two `curl` commands above and `tail -n 50 /opt/p10/exp/services/*.log`, not with `tmux ls`.
  - Start a copy only when both ports are free (`ss -ltn | grep -E ':(8000|8100) '` prints nothing) and `nvidia-smi` shows no leftover server. If B has to start them while A is away, B uses B's own tmux session and the same log files, and tells A.
  - The tool server runs the `kb/` code of the clone it was started from. After B pushes a `kb/` change, the member who started it pulls and restarts it.
  - **Tool server**, port 8100 (`asr/server.py`, FastAPI). It loads OWSM-CTC, Whisper and the RAG index once. On a 24 GB GPU, start it before vLLM; on the 48 GB GPU the order does not matter.
  - **vLLM**, port 8000:
    ```bash
    vllm serve Qwen/Qwen2.5-7B-Instruct --enable-auto-tool-choice --tool-call-parser hermes --gpu-memory-utilization 0.5 --max-model-len 16384 --host 127.0.0.1 --port 8000
    ```
    These flags are for the 48 GB `g6e.2xlarge`. On a 24 GB GPU, use 0.75 and 8192 instead, and `whisper-large-v3-turbo` in the tool server (README, Compute).

## Environments

- **`llm` env:** `vllm==0.33.0`, which pins torch 2.14.0 and transformers <5.21. Also `openai`, `google-genai` and `python-dotenv`.
- **`audio` env:** `espnet==202611`, `torch==2.14.*`, `torchaudio==2.11.*`, `transformers`, `whisper-normalizer`, `jiwer`, `rapidfuzz`, `jellyfish`, `sentence-transformers`, `pypdf`, `fastapi`, `uvicorn`, `soundfile`, `librosa`, `pyyaml` and `datasets`.
- **Pinned versions:** save `uv pip freeze` from each env to `envs/audio.txt` and `envs/llm.txt`, and commit both files.
- **espnet 202611 API:** it has a unified API. Read the installed source before coding, rather than following old tutorials.
  - Use `espnet2.bin.s2t_inference.Speech2Text`: `from_pretrained`, `best_path`, `__call__` with `beam_size` and `nbest`, and `ctc_log_probs`.
  - Forced alignment is under `espnet2.bin`.
  - `Speech2TextGreedySearch` and `s2t_ctc_align` are deprecated.
- **Models:**
  - `espnet/owsm_ctc_v4_1B`;
  - `openai/whisper-large-v3` (`openai/whisper-large-v3-turbo` on 24 GB);
  - `Qwen/Qwen2.5-7B-Instruct`;
  - `BAAI/bge-small-en-v1.5`.

## Data

The core plan uses Earnings-21 and ConEC only.

- **Sources:**
  - Audio: the Hugging Face dataset `Revai/earnings21`.
  - Rev text files: GitHub `revdotcom/speech-datasets` (earnings21 metadata CSVs and nlp references).
  - ConEC: GitHub `huangruizhe/ConEC` (earnings21 timestamps, wer_tags, context word lists, context PDFs and participant names). ConEC has no license file, so never commit or share its files.
- **Check the layout first:** put the raw files under `data/earnings21/raw/`, in the layout given in the docstring of `data_prep/earnings21/e21_split_counts.py`, then run that script. It must reproduce these counts:

  | Split | Segments | Core entities |
  |---|---|---|
  | dev | 688 | 1,089 |
  | Eval-10 | 1,820 | 2,466 |
  | Test-B | 4,314 | 5,734 |
- **Manifests:** write `data_prep/earnings21/build_manifests.py`, which produces `data/earnings21/{dev,eval10,testB}.jsonl`.
  - Each line holds utt_id, call, t0, t1, the reference words and the entity spans.
  - It applies the final rule: segments of at most 29.5 s, over-long sentences split, 0.1 s pre-roll.
- **Splits:**
  - dev calls: 4364366, 4385388, 4375653, 4384744;
  - Eval-10 calls: those listed in `eval10-file-metadata.csv`;
  - Test-B: the other 29 calls.

## Code to build

Owners follow README "Who does what". Keep modules small, and test each one on 5 segments before running a full split.

| Path | Owner | Content |
|---|---|---|
| `asr/frontend.py` | A | h0 (greedy), 5-best, word times and confidences → `cache/frontend/<split>.jsonl` |
| `asr/server.py` | A | Tool server: `listen_full`, `listen_span`, `verify`, `/health`; `redecode_with_hints` is a stretch goal |
| `kb/lookup.py`, `kb/rag.py` | B | `lookup_terms`; `search_docs`, with one RAG index per call built from its PDF text and participant names |
| `agent/` | B | Prompts, the ReAct loop over vLLM's OpenAI-compatible API, flow (a), and the harness |
| `baselines/` | B | B0 (copies h0), B1-Q (vLLM), B1-F (Gemini via `google-genai`) |
| `eval/metrics.py`, `eval/stats.py` | B | Normalization, entity accuracy, WER, harm, bootstrap by call, McNemar; start from `eval/edit_eval.py` |
| `scripts/run.py` | A+B | One entry point: `--system b0\|b1q\|b1f\|agent --split dev\|eval10\|testB --config configs/<name>.yaml` |

Contracts (README, System). Change them only after telling the other member.

- **Edits:**
  - A span is [w_start, w_end) over h0 words.
  - An edit is {w_start, w_end, replacement of at most 4 words}.
  - A segment gets at most 3 edits, or abstains.
- **Tools:** `POST 127.0.0.1:8100/tool/<name>` with JSON arguments returns `{ok, result, latency_s, gpu_s, cache_hit}`.
- **Run outputs:**
  - `exp/<run_id>/outputs.jsonl`: one record per segment, with utt_id, final hypothesis, edits, abstain, tool calls, tokens and latency.
  - `exp/<run_id>/run.log`.
  - `results/<run_id>/config.yaml` and `results/<run_id>/metrics.json`.
  - `run_id` = `<YYYYMMDD-HHMM>_<system>_<split>_<config>`.

## Long jobs and monitoring

- **Starting jobs:** start long jobs with `nohup ... > exp/<run_id>/run.log 2>&1 &` or in a named tmux window. Never run them as a foreground command, because a session restart would kill them.
- **Resumable runners:**
  - skip utt_ids already in `outputs.jsonl`;
  - flush after every segment;
  - log `[progress] k/N` every 50 segments and `[metrics]` at the end.
- **Batch runs:** send 16–32 concurrent requests to vLLM.
- **Watching jobs:** use the Monitor tool instead of polling:
  ```bash
  tail -F exp/<run_id>/run.log | grep --line-buffered -E "Traceback|Error|out of memory|\[metrics\]"
  ```
  `/loop 15m <check>` also works, but only while this session is open and idle.
- **GPU and reporting:** check `nvidia-smi` before starting another GPU job. Report each finished run to the user with its headline numbers.

## Test-set discipline

- Tune prompts, θ and τ on dev only.
- Before the freeze, the front end may decode the test splits, but test outputs are never scored or inspected.
- To freeze, once both members have pushed their dev configurations, one member runs `git pull --rebase --autostash && git push origin main && git tag freeze-v1 && git push origin freeze-v1`. The other runs `git pull --rebase --autostash && git fetch --tags`, and starts test runs only when `git rev-parse freeze-v1 origin/main` prints the same hash twice.
- After the freeze, each test configuration runs once. Rerun only after a crash, and say so in the commit message.

## Git

- Pull with `git pull --rebase --autostash`. Commit small and often, and push to main. Never force-push or rewrite history.
- Stage explicit paths only. Never commit:
  - `data/`, `cache/`, `models/` or `exp/`;
  - audio, model weights or ConEC files;
  - `.env` or API keys;
  - per-segment outputs that contain reference text.

  `results/` holds small summaries only.
- Commit under the member's own git identity. Do not add AI attribution lines, such as Co-Authored-By, to commit messages.
- Edit README.md only for real changes to the plan or the status. It stays the single plan document.
