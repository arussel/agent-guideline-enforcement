#!/usr/bin/env bash
# usage: dump-spec.sh <repo_dir> <out.yaml>
# Compiles the app, starts it, saves the OpenAPI spec it serves, then stops it.
set -uo pipefail
REPO="$1"; OUTFILE="$2"; PORT=8080
LOG="$(mktemp -d)"
cd "$REPO" || exit 5
lsof -ti tcp:$PORT | xargs kill 2>/dev/null
./sbtx -batch compile > "$LOG/compile.log" 2>&1 || { echo "COMPILE FAILED"; tail -60 "$LOG/compile.log"; exit 3; }
./sbtx -batch run > "$LOG/run.log" 2>&1 &
SBT_PID=$!
rm -f "$OUTFILE"
for _ in $(seq 1 90); do
  curl -sf "http://localhost:$PORT/docs/docs.yaml" -o "$OUTFILE" && break
  sleep 2
done
lsof -ti tcp:$PORT | xargs kill 2>/dev/null
kill "$SBT_PID" 2>/dev/null
[ -s "$OUTFILE" ] || { echo "APP DID NOT START (or the spec is not at /docs/docs.yaml)"; tail -60 "$LOG/run.log"; exit 4; }
echo "spec saved to $OUTFILE"
