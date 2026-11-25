#!/usr/bin/env bash
# Run frozen test configurations on one split, at most MAX at a time, each once (CLAUDE.md, Test-set discipline).
# Each job starts through scripts/tmux_run.sh (its own window of the tmux session `jobs`); the queue itself waits for
# them, so start the queue in a tmux window too, never as a Claude Code background task:
#   tmux new-window -d -t jobs -n queue-eval10 "scripts/test_queue.sh eval10 3 b0:b0 b1q:b1q ... 2>&1 | tee -a exp/worklogs/<date>_B_queue-eval10.log; exec bash"
# Usage: scripts/test_queue.sh <split> <max_parallel> <system>:<config> [...]   (config = configs/<config>.yaml)
#        P10_DRY_RUN=1 scripts/test_queue.sh ...   prints the checks and the jobs without starting anything
# Before each start on a test split: the FROZEN check of CLAUDE.md (retried 3 times, 30 s apart; the queue stops when
# it fails). Before every start: `ls -d exp/*_<system>_<split>_<config>` must print nothing; a configuration that was
# already started is skipped and reported (a crashed run is resumed by hand, with its own run_id, after a look at its
# run.log).
# The queue logs job names, run_ids, times and exit lines only.
set -uo pipefail
[ $# -ge 3 ] || { echo "usage: $0 <split> <max_parallel> <system>:<config> [...]" >&2; exit 2; }
split=$1; max=$2; shift 2
cd "$(dirname "$0")/.."
py=/opt/p10/venvs/llm/bin/python
dry=${P10_DRY_RUN:-0}

frozen() {
  local p=(':(top)' ':(top,exclude)steps' ':(top,exclude)results' ':(top,exclude)analysis' ':(top,exclude)report'
           ':(top,exclude)README.md' ':(top,exclude)CLAUDE.md')
  git pull -q --rebase --autostash && git fetch -q --tags && git diff --quiet freeze-v1 -- "${p[@]}" \
    && test -z "$(git status --porcelain -- "${p[@]}")" && echo FROZEN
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
  ok=
  if [ "$split" = dev ]; then ok=1; fi  # the check is for test splits; dev runs (tests of this queue) skip it
  for attempt in 1 2 3; do
    [ -n "$ok" ] && break
    if [ "$(frozen 2>/dev/null | tail -1)" = FROZEN ]; then ok=1; break; fi
    sleep 30
  done
  if [ -z "$ok" ]; then
    echo "[queue] $(date -Is) the FROZEN check failed before $system:$config: stop (running: ${running[*]:-none})"
    exit 3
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
  scripts/tmux_run.sh "$run_id" "$py" -I scripts/run.py --system "$system" --split "$split" --config "configs/$config.yaml"
  running+=("$run_id")
  echo "[queue] $(date -Is) started $run_id"
  sleep 61  # the next run_id gets another minute even for the same config name
done
while [ "${#running[@]}" -gt 0 ]; do sleep 30; reap; done
echo "[queue] $(date -Is) all jobs ended"
