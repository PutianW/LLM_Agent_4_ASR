@README.md

# Operating instructions for Claude Code on the AWS instance

README.md (imported above) is the plan: what to build, and in which order. This file says how to work on the instance. If the two conflict, the README's scope and timeline win, and you tell the user.

## At the start of every session

1. Find out what is done.
   - Run `git pull --rebase --autostash`.
   - Read `git log --oneline -15`, the README timeline, and the Next section of the newest step summary of each track (`ls steps/`).
   - Look at the end of the newest `exp/*/run.log` files: a run that finished or crashed since the last step still needs its step.
2. Check the machine.
   - Run `nvidia-smi`, `df -h /opt/p10` and `tmux ls`.
   - Check that the shared services answer: `curl -s 127.0.0.1:8000/v1/models` and `curl -s 127.0.0.1:8100/health`.
3. Work on the first unfinished core item of the README timeline: finish earlier rows' items first, then today's. One member does both tracks (README, Who does what); if the kickoff message limits this session to track A or B, take only that track's items. Start stretch goals only after every core item of the day runs end to end.
4. Ask the user first before:
   - anything that needs sudo or a new secret;
   - deleting data;
   - spending beyond the README budget;
   - changing the plan;
   - the first Gemini API call of a session, unless the user has said in this session that Gemini billing is on (the free tier may use what it is sent, and ConEC has no license).

   Do not ask about routine coding or running steps.

## Machine layout

- **User and clones:** one Linux user without sudo runs Claude Code and owns the clone and `/opt/p10`; `ubuntu` does the sudo work. An optional second session uses a second clone of the same user (README, Working with Claude Code).
- **Shared storage:** shared, git-ignored data lives in `/opt/p10/`. In each clone, `data`, `cache`, `models` and `exp` are symlinks to `/opt/p10/{data,cache,models,exp}`.
- **Virtual environments:** they live outside the repo, in `/opt/p10/venvs/audio` and `/opt/p10/venvs/llm` (uv, Python 3.12).
  - uv keeps their Python in `/opt/p10/python` (`UV_PYTHON_INSTALL_DIR`, set in `~/.bashrc`), so that everything the project installs stays under `/opt/p10`. `readlink -f /opt/p10/venvs/*/bin/python` must point there.
  - After adding a package to either env, update `envs/*.txt`.
- **Secrets:** they are in the clone's `.env` (`HF_TOKEN`, `GEMINI_API_KEY`). Never print, log or commit them. Search the clone with the Grep tool, never with a recursive grep (`-r`, `-R` or `--recursive` anywhere in the command, or `rgrep`): it prints `.env` lines into the transcript.
- **Model cache:** downloads go to one shared Hugging Face cache, `HF_HOME=/opt/p10/models/hf` (also set in `.env`), so each model is downloaded once, for every clone and session.
- **Shared services:** all sessions use one vLLM server and one tool server, bound to 127.0.0.1.
  - Start and restart them in the tmux session `services`. With a second session, only the track-A session does this.
  - Each server appends its console output to a shared log: end its command with `2>&1 | tee -a /opt/p10/exp/services/<name>.log`, where `<name>` is `tool` or `vllm` (create the folder first).
  - Check them with the two `curl` commands above and `tail -n 50 /opt/p10/exp/services/*.log`.
  - Start a copy only when both ports are free (`ss -ltn | grep -E ':(8000|8100) '` prints nothing) and `nvidia-smi` shows no leftover server.
  - The tool server runs the `asr/` and `kb/` code of the clone it was started from: after a change to either is pushed, pull in that clone and restart the server.
  - Before restarting a service, look for runs in flight (`tmux ls`, the newest `exp/*/run.log` files). Restart under a running run only if its runner retries (Resumable runners), and during a test run restart only a service that is down.
  - **Tool server**, port 8100 (`asr/server.py`, FastAPI). It loads OWSM-CTC, Whisper and the RAG index once. On a 24 GB GPU, start it before vLLM; on the 48 GB GPU the order does not matter.
  - **vLLM**, port 8000:
    ```bash
    VLLM_USE_FLASHINFER_SAMPLER=0 vllm serve Qwen/Qwen2.5-7B-Instruct --enable-auto-tool-choice --tool-call-parser hermes --gpu-memory-utilization 0.5 --max-model-len 16384 --host 127.0.0.1 --port 8000
    ```
    These flags are for the 48 GB `g6e.2xlarge`. On a 24 GB GPU, use 0.75 and 8192 instead, and `whisper-large-v3-turbo` in the tool server (README, Compute). `VLLM_USE_FLASHINFER_SAMPLER=0` makes vLLM sample with PyTorch: its default FlashInfer sampler is compiled with nvcc at first use, and the AMI has the NVIDIA driver but no CUDA toolkit, so vLLM crashes without it.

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

Tracks follow README "Who does what". Keep modules small, and test each one on 5 dev segments before running a full split.

| Path | Track | Content |
|---|---|---|
| `asr/frontend.py` | A | h0 (greedy), 5-best, word times and confidences → `cache/frontend/<split>.jsonl` |
| `asr/server.py` | A | Tool server: `listen_full`, `listen_span`, `verify`, `/health`; `redecode_with_hints` is a stretch goal |
| `kb/lookup.py`, `kb/rag.py` | B | `lookup_terms`; `search_docs`, with one RAG index per call built from its PDF text and participant names |
| `agent/` | B | Prompts, the ReAct loop over vLLM's OpenAI-compatible API, flow (a), and the harness |
| `baselines/` | B | B0 (copies h0), B1-Q (vLLM), B1-F (Gemini via `google-genai`) |
| `eval/metrics.py` | B | Normalization, entity accuracy, WER, harm; start from `eval/edit_eval.py` |
| `analysis/` | B | Written after the freeze: `analysis/stats.py` (bootstrap by call, McNemar), tables and figures. The FROZEN check skips it (Test-set discipline). |
| `scripts/run.py` | A+B | One entry point: `--system b0\|b1q\|b1f\|agent --split dev\|eval10\|testB --config configs/<name>.yaml` |

Contracts (README, System). A change to one goes into the same commit as the changes to every module that uses it.

- **Edits:**
  - A span is [w_start, w_end) over h0 words.
  - An edit is {w_start, w_end, replacement of at most 4 words}.
  - A segment gets at most 3 edits, or abstains.
- **Tools:** `POST 127.0.0.1:8100/tool/<name>` with JSON arguments returns `{ok, result, latency_s, gpu_s, cache_hit}`.
- **Run outputs:**
  - `exp/<run_id>/outputs.jsonl`: one record per segment, with utt_id, final hypothesis, edits, abstain, tool calls, tokens and latency. An agent record also lists every edit the agent proposed, with its evidence-rule result and its CTC-check Δ; both are computed for every proposed edit (one failing never skips the other), so that τ can be tuned and E4's variants without them scored from the default run.
  - `exp/<run_id>/run.log`.
  - `results/<run_id>/config.yaml` and `results/<run_id>/metrics.json`.
  - `run_id` = `<YYYYMMDD-HHMM>_<system>_<split>_<config>`.

## Long jobs and monitoring

- **Starting jobs:** start long jobs in a named tmux window with `... 2>&1 | tee -a exp/<run_id>/run.log`, or with `nohup ... >> exp/<run_id>/run.log 2>&1 &` in an ordinary Bash call that returns at once, so that a resumed run appends to its log. Never start one as a foreground command or as a Claude Code background task: not with the Bash tool's `run_in_background`, not as a foreground command left to move to the background at its timeout, and not as a background command of a subagent. Claude Code stops its background tasks, with their `nohup` and `setsid` children, when it exits, when the subagent that started them ends, and under memory pressure once the session has been idle for 30 minutes; a tmux window survives all three.
- **Logs of short commands:** run installs, downloads, data preparation, tests and evaluation as `set -o pipefail; <command> 2>&1 | tee -a exp/worklogs/<YYYYMMDD>_<A|B>_<slug>.log`, with the slug of the step they belong to (`mkdir -p exp/worklogs` first). Never write or rebuild a log by hand.
- **Resumable runners:**
  - log `[code] <git describe --always --dirty>` first (commit and push the code before a full-split run, so that this names a commit on `origin/main`);
  - skip utt_ids already in `outputs.jsonl`;
  - flush after every segment;
  - treat a failed call to vLLM, the tool server or the Gemini API (connection refused, timeout, HTTP 5xx, 402 or 429) as an outage, not as the segment's outcome: retry with backoff for up to 10 minutes (a tool-server restart takes a minute or more), never cache the failed call, then exit non-zero without writing that segment's record, so that resuming redoes it. A tool's own `ok: false` answer and an invalid LLM reply are outcomes and are recorded as usual. Count the retries in the `[metrics]` line. A run that stops this way has crashed (Test-set discipline);
  - log `[progress] k/N` every 50 segments and `[metrics] split=<split> ...` at the end. Before the freeze, a run on `eval10` or `testB` computes no scores: its `[metrics]` line holds counts, timings and cost only.
- **Logs that can be committed:** `run.log`, the worklogs and the server logs hold utt_ids, counts, timings, metrics, package and file names, and errors only. They never hold transcripts, reference text or entities, prompts, tool results, ConEC words, passages or names, or keys, because their copies go into the repo (Step summaries). Per-segment details, including tool calls and their results, go to `outputs.jsonl`.
  - Libraries log text too: ESPnet logs every decoded hypothesis at INFO (`best hypo: ...`). So call `logging.basicConfig(level=logging.WARNING)`, and log your own lines through a named logger set to INFO: `log = logging.getLogger("p10"); log.setLevel(logging.INFO)`.
- **Batch runs:** send 16–32 concurrent requests to vLLM.
- **Watching jobs:** use the Monitor tool instead of polling:
  ```bash
  tail -F exp/<run_id>/run.log | grep --line-buffered -E "Traceback|Error|out of memory|\[metrics\]"
  ```
  `/loop 15m <check>` also works, but only while this session is open and idle.
- **GPU and reporting:** check `nvidia-smi` before starting another GPU job. Report each finished run to the user with its headline numbers (for a test-split run before the freeze, only that it ran, its time and its cost), and save it as a step or as part of one (below).

## Step summaries

Each finished step leaves a summary and its logs in the repo, so that later sessions and the report can see what happened without the instance's `exp/`.

- **A step** is a unit of work you report to the user: a numbered task from the kickoff message, an item of today's timeline row, or a finished full-split run (a front-end decode, a baseline, an agent configuration). A 5-segment test, a debugging rerun and the runs of one tuning sweep are not steps of their own: they belong to the step they serve, which lists their run_ids. A failed or abandoned step gets one too, with status `failed` or `partial`.
- **Layout:** `steps/<YYYYMMDD-HHMM>_<A|B>_<slug>/`, where A or B is the step's track, holds `summary.md` and `logs/`. One folder per step; leave the folders of earlier steps as they are.
- **Procedure:**
  1. Commit and push the step's code first, so that the Code row of `summary.md` names a commit on `origin/main` (`git pull --rebase` gives an unpushed commit a new hash). Then create the folder and copy the logs, for example:
     ```bash
     python3 scripts/save_step.py new --track A --slug frontend-dev --title "OWSM front end on dev" exp/<run_id>/run.log exp/worklogs/<YYYYMMDD>_A_frontend-dev.log
     ```
     It copies each log into `logs/` (a file over 1 MB keeps its first 200 and last 2,000 lines), redacts keys, writes a `summary.md` template and checks the copies. The Runs row lists each run_id with the `[code]` commit from its `run.log`.
  2. Replace every TODO line in `summary.md`: what was done and why; the exact commands; headline numbers with their split and run_id; cost (wall time, GPU-hours, API dollars); problems and fixes; the next step. Inputs and outputs are named by their paths under `exp/`, `cache/` or `data/`, which stay on the instance.
  3. Run `python3 scripts/save_step.py check steps/<step_id>`; it must end with `OK`. It fails on TODO lines, keys, a file over 1 MB or a folder over 5 MB, files that must not be committed, dumped prompts, 8-word runs of reference text, scores in a test split's `[metrics]` lines before the freeze, and files that `.gitignore` would leave out. `OK` does not prove that a log is clean: the check cannot see ConEC word-list words (in lookups or prompts), PDF passages, participant names or single entities, so do not copy a log that may hold them.
  4. Commit the folder and push: `git add steps/<step_id>`.
- **What goes in `logs/`:** run logs (`exp/<run_id>/run.log`); the step's worklogs from `exp/worklogs/` (installs, downloads, data preparation, tests and evaluation: totals only, no per-segment or per-entity lines); for a step that started or restarted a service, its log from `/opt/p10/exp/services/`. Never `outputs.jsonl` or other per-segment outputs, PDFs or other ConEC files, or audio.
- **Before the freeze,** a step on a test split records that it ran, how long it took and what it cost, but no scores.

## Test-set discipline

- Tune prompts, θ and τ on dev only.
- Before the freeze, the front end may decode the test splits, but test outputs are never scored or inspected.
- Freeze when the user says so, once the dev configurations are pushed: `git pull --rebase --autostash && git push origin main && git tag freeze-v1 && git push origin freeze-v1`.
- After the tag, new steps and results move `origin/main` past it; that is expected. Before each test run (a start or a resume), run this in your clone, and start the run only if it prints `FROZEN` (otherwise ask the user):
  ```bash
  p=(':(top)' ':(top,exclude)steps' ':(top,exclude)results' ':(top,exclude)analysis' ':(top,exclude)report' ':(top,exclude)README.md' ':(top,exclude)CLAUDE.md'); git pull --rebase --autostash && git fetch --tags && git diff --quiet freeze-v1 -- "${p[@]}" && test -z "$(git status --porcelain -- "${p[@]}")" && echo FROZEN
  ```
  It skips only `steps/`, `results/`, `analysis/`, `report/`, README.md and CLAUDE.md, which cannot change a run's outputs. Any other new or changed file, committed or not, fails it: after the freeze, put statistics, table and figure code in `analysis/` and the report in `report/`, and ask the user before changing anything else.
  Before the first test run, pass this check in the clone the tool server runs from, then restart the server from that clone, so that it serves the frozen `asr/` and `kb/` code.
- Before the first test run on a split, check that the split's front-end decode in `cache/frontend/` came from the frozen front end: take the `[code]` commit from that decode's `run.log` (a missing or `-dirty` one counts as changed) and run `git diff --stat <commit> freeze-v1 -- asr/ data_prep/ configs/`. If a file the front end uses has changed, move the old decode aside (do not delete it) and decode the split again from the frozen code before any test run reads it. This is decoding, not scoring.
- After the freeze, each test configuration runs once. Rerun only after a crash, and say so in the commit message.
- The default agent is also E2 (b), E3 (both) and E4 (budget 8), so it runs once per split and serves all four. E4's variants without the evidence rule and without the CTC check are scored from its outputs (Run outputs, above).
- Before starting a test run, run `ls -d exp/*_<system>_<split>_<config>`. If it prints a folder, that configuration has already been started: do not start it again unless its `run.log` ends in a crash.

## Git

- Pull with `git pull --rebase --autostash`. Commit small and often, and push to main. Never force-push or rewrite history.
- Stage explicit paths only. Never commit:
  - `data/`, `cache/`, `models/` or `exp/`;
  - audio, model weights or ConEC files;
  - `.env` or API keys;
  - per-segment outputs that contain reference text.

  `results/` holds small summaries only. Logs reach the repo only as checked copies in `steps/` (Step summaries).
- Commit under the member's git identity (PutianW, from `git config`). Do not add AI attribution lines, such as Co-Authored-By, to commit messages.
- Edit README.md only for real changes to the plan; progress is recorded in `steps/`. README stays the single plan document.
