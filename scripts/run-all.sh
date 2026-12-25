#!/usr/bin/env bash
# usage: run-all.sh [reps]   Runs every arm x task, rep by rep, so a model or API change mid-way hits all arms alike.
# Safe to re-run: finished runs are skipped.
set -uo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
REPS="${1:-3}"
for rep in $(seq 1 "$REPS"); do
  for task in 1-bookmarks 2-reports 3-history; do
    for arm in 0-baseline 1-memory 2-skill 3-reviewer 4-linter 5-combined; do
      "$DIR/run-one.sh" "$arm" "$task" "$rep" || { echo "stopping: $arm $task r$rep failed" >&2; exit 1; }
    done
  done
done
