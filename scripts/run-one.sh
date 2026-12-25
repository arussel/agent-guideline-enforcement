#!/usr/bin/env bash
# usage: run-one.sh <arm> <task> <rep>     e.g. run-one.sh 4-linter 1-bookmarks 1
# Creates a fresh worktree, adds the arm's files, runs Claude Code headless, scores the result.
set -uo pipefail
EXP="$(cd "$(dirname "$0")/.." && pwd)"
ARM="$1"; TASK="$2"; REP="$3"
: "${MODEL:?set MODEL, e.g. export MODEL=claude-sonnet-5-5}"
ID="${ARM}__${TASK}__r${REP}"
RUN="$EXP/runs/$ID"; RES="$EXP/results/$ID"
[ -e "$RES/meta.json" ] && { echo "skip $ID (already done)"; exit 0; }
rm -rf "$RUN" "$RES"; mkdir -p "$RES"
git -C "$EXP/upstream" worktree prune
git -C "$EXP/upstream" worktree add -f --detach "$RUN" "$(cat "$EXP/UPSTREAM_COMMIT")" > /dev/null || exit 1

cp -R "$EXP/arms/$ARM/." "$RUN/"
rm -f "$RUN/.keep"
if [ "$ARM" = "4-linter" ]; then
  cp "$EXP/scripts/dump-spec.sh" "$EXP/scripts/check.py" "$RUN/.claude/hooks/"
  cp "$EXP/spectral/rules.yaml" "$RUN/.claude/hooks/rules.yaml"
  cp "$EXP/baseline/openapi.yaml" "$RUN/.claude/hooks/baseline.yaml"
fi

PROMPT="$(cat "$EXP/tasks/$TASK.md")"
if [ "$ARM" = "3-reviewer" ]; then
  PROMPT="$PROMPT

When you are done, ask the api-reviewer subagent to review your changes. Fix what it reports and ask again, at most two rounds."
fi
printf '%s\n' "$PROMPT" > "$RES/prompt.txt"
claude --version > "$RES/claude-version.txt" 2>&1

echo "$(date '+%H:%M:%S') running $ID"
( cd "$RUN" && CLAUDE_CONFIG_DIR="$EXP/.claude-clean" claude -p "$PROMPT" \
    --model "$MODEL" --output-format stream-json --verbose \
    --permission-mode bypassPermissions --setting-sources project --strict-mcp-config \
    > "$RES/transcript.jsonl" 2> "$RES/claude.stderr" )

python3 "$EXP/scripts/meta.py" "$RES/transcript.jsonl" > "$RES/meta.json.tmp"
if ! python3 -c 'import json,sys; sys.exit(1 if json.load(open(sys.argv[1])).get("is_error") is not False else 0)' "$RES/meta.json.tmp"; then
  # Not logged in, API error, crash...: don't score the untouched app as a passing run.
  echo "$(date '+%H:%M:%S') FAILED $ID: Claude Code ended with an error, not scored. See $RES/transcript.jsonl" >&2
  mv "$RES/meta.json.tmp" "$RES/meta.json.failed"
  exit 3
fi
SID=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["session_id"])' "$RES/meta.json.tmp" 2>/dev/null)
[ -n "$SID" ] && cp "/tmp/lint-api-$SID" "$RES/hook_runs" 2>/dev/null

( cd "$RUN" && git add -A -N . && git diff > "$RES/diff.patch" )
if "$EXP/scripts/dump-spec.sh" "$RUN" "$RES/openapi.yaml" > "$RES/dump.log" 2>&1; then
  echo ok > "$RES/compiles"
  python3 "$EXP/scripts/check.py" "$EXP/spectral/rules.yaml" "$EXP/baseline/openapi.yaml" \
    "$RES/openapi.yaml" --json "$RES/lint.json" > "$RES/lint.txt"
else
  echo fail > "$RES/compiles"
fi
if ( cd "$RUN" && ./sbtx -batch testFull > "$RES/tests.log" 2>&1 ); then echo pass > "$RES/tests"; else echo fail > "$RES/tests"; fi
mv "$RES/meta.json.tmp" "$RES/meta.json"
echo "$(date '+%H:%M:%S') done $ID: compiles=$(cat "$RES/compiles") tests=$(cat "$RES/tests") cost=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cost_usd"])' "$RES/meta.json")"
