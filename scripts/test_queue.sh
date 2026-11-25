#!/usr/bin/env bash
# Run frozen test configurations on one split, at most MAX at a time, each once (CLAUDE.md, Test-set discipline).
# Each job starts through scripts/tmux_run.sh (its own window of the tmux session `jobs`); the queue itself waits for
# them, so start the queue in a tmux window too, never as a Claude Code background task:
#   tmux new-window -d -t jobs -n queue-eval10 "scripts/test_queue.sh eval10 3 b0:b0 b1q:b1q ... 2>&1 | tee -a exp/worklogs/<date>_B_queue-eval10.log; exec bash"
# Usage: scripts/test_queue.sh <split> <max_parallel> <system>:<config> [...]   (config = configs/<config>.yaml)
#        P10_DRY_RUN=1 scripts/test_queue.sh ...   prints the checks and the jobs without starting anything
# Before each start on a test split: the FROZEN check of CLAUDE.md. Its network part (git pull, fetch --tags) is
# retried with backoff for up to an hour, with git's error in the log; the queue stops when the tree differs from
# freeze-v1 or has uncommitted changes outside the excluded paths, or when the network part keeps failing. Before every start: `ls -d exp/*_<system>_<split>_<config>` must print nothing; a configuration that was
# already started is skipped and reported (a crashed run is resumed by hand, with its own run_id, after a look at its
# run.log).
# The queue logs job names, run_ids, times and exit lines only.
set -uo pipefail
[ $# -ge 3 ] || { echo "usage: $0 <split> <max_parallel> <system>:<config> [...]" >&2; exit 2; }
split=$1; max=$2; shift 2
cd "$(dirname "$0")/.."
py=/opt/p10/venvs/llm/bin/python
dry=${P10_DRY_RUN:-0}

sync_repo() {  # the network part of the FROZEN check (pull, fetch --tags): retried with backoff for up to an hour
  local wait=30 t0 out
  t0=$(date +%s)
  while true; do
    if out=$(timeout 300 git pull -q --rebase --autostash 2>&1 && timeout 300 git fetch -q --tags 2>&1); then
      return 0
    fi
    echo "[queue] $(date -Is) git pull/fetch failed: $(printf '%s' "$out" | tail -1 | cut -c1-160)" >&2  # to the log
    [ $(( $(date +%s) - t0 )) -ge 3600 ] && return 1
    sleep "$wait"; [ "$wait" -lt 300 ] && wait=$((wait * 2))
  done
}

frozen() {  # CLAUDE.md's FROZEN check; prints FROZEN, or the part that failed
  local p=(':(top)' ':(top,exclude)steps' ':(top,exclude)results' ':(top,exclude)analysis' ':(top,exclude)report'
           ':(top,exclude)README.md' ':(top,exclude)CLAUDE.md')
  sync_repo || { echo "git pull/fetch kept failing for an hour"; return 1; }
  git diff --quiet freeze-v1 -- "${p[@]}" || { echo "the tree differs from freeze-v1"; return 1; }
  test -z "$(git status --porcelain -- "${p[@]}")" || { echo "uncommitted changes outside the excluded paths"; return 1; }
  echo FROZEN
}

window_alive() {  # the job's tmux window (named by its run_id) still exists
  tmux list-windows -t "${P10_TMUX_SESSION:-jobs}" -F '#{window_name}' 2>/dev/null | grep -qxF "$1"
}

finished() {  # the run.log of a started job has its [exit] line
  grep -q '^\[exit\]' "exp/$1/run.log" 2>/dev/null
}

running=()
reap() {
  local keep=() r
  for r in "${running[@]}"; do
    if finished "$r"; then
      echo "[queue] $(date -Is) done $r: $(grep '^\[exit\]' "exp/$r/run.log" | tail -1)"
    elif ! window_alive "$r" && ! finished "$r"; then  # killed by hand or by tmux: no [exit] line will come
      echo "[queue] $(date -Is) lost $r: its tmux window is gone and its run.log has no [exit] line"
    else
      keep+=("$r")
    fi
  done
  running=("${keep[@]}")
}

echo "[queue] $(date -Is) split=$split max=$max jobs=$* code=$(git describe --always --dirty)"
for job in "$@"; do
  system=${job%%:*}; config=${job#*:}
  [ -f "configs/$config.yaml" ] || { echo "[queue] no configs/$config.yaml: stop"; exit 2; }
  while [ "${#running[@]}" -ge "$max" ]; do sleep 30; reap; done
  if [ "$split" != dev ]; then  # the check is for test splits; dev runs (tests of this queue) skip it
    why=$(frozen | tail -1)
    if [ "$why" != FROZEN ]; then
      echo "[queue] $(date -Is) the FROZEN check failed before $system:$config ($why): stop (running: ${running[*]:-none})"
      exit 3
    fi
  fi
  earlier=$(ls -d exp/*_"${system}_${split}_${config}" 2>/dev/null || true)
  if [ -n "$earlier" ]; then
    echo "[queue] $(date -Is) skip $system:$config, already started: $earlier"
    continue
  fi
  run_id="$(date +%Y%m%d-%H%M)_${system}_${split}_${config}"
  if [ "$dry" = 1 ]; then
    echo "[queue] dry run: would start $run_id"
    continue
  fi
  if ! scripts/tmux_run.sh "$run_id" "$py" -I scripts/run.py --system "$system" --split "$split" --config "configs/$config.yaml"; then
    echo "[queue] $(date -Is) could not start $run_id: stop (running: ${running[*]:-none})"
    exit 4
  fi
  running+=("$run_id")
  echo "[queue] $(date -Is) started $run_id"
  sleep 61  # the next run_id gets another minute even for the same config name
done
while [ "${#running[@]}" -gt 0 ]; do sleep 30; reap; done
echo "[queue] $(date -Is) all jobs ended"
