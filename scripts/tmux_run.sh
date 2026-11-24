#!/usr/bin/env bash
# Start a long job in its own window of the tmux session `jobs` (CLAUDE.md, Long jobs and monitoring). Its output is
# appended to exp/<run_id>/run.log, so a resumed run continues the same log; the command gets `--run-id <run_id>`.
# HF_HOME points at the shared model cache and the Hub is used offline (every model is already cached).
# Usage:   scripts/tmux_run.sh <run_id> <command> [args...]
# Example: scripts/tmux_run.sh 20261124-2100_frontend_eval10_owsm_ctc \
#            /opt/p10/venvs/audio/bin/python -I asr/frontend.py --split eval10 --config configs/owsm_ctc.yaml
# To resume a crashed run, start it again with the same run_id.
set -euo pipefail
[ $# -ge 2 ] || { echo "usage: $0 <run_id> <command> [args...]" >&2; exit 2; }
run_id=$1; shift
cd "$(dirname "$0")/.."
mkdir -p "exp/$run_id"
if [ -z "${HF_HOME:-}" ] && [ -f .env ]; then HF_HOME=$(sed -n 's/^HF_HOME=//p' .env | tr -d "\"'"); fi
session=${P10_TMUX_SESSION:-jobs}
tmux has-session -t "$session" 2>/dev/null || tmux new-session -d -s "$session" -n shell -c "$PWD"
cmd="$(printf '%q ' "$@")--run-id $(printf '%q' "$run_id")"
log="exp/$run_id/run.log"
tmux new-window -d -t "$session" -n "$run_id" -c "$PWD" \
  "export HF_HOME=$(printf '%q' "${HF_HOME:-/opt/p10/models/hf}") HF_HUB_OFFLINE=\${HF_HUB_OFFLINE:-1} PYTHONUNBUFFERED=1; set -o pipefail; $cmd 2>&1 | tee -a $log; echo \"[exit] \$? \$(date -Is)\" | tee -a $log; exec bash"
echo "started $run_id in tmux session $session (log: $log)"
