#!/usr/bin/env bash
# Real-browser end-to-end suite (Playwright + headless Chromium) for the Streamlit study app.
#   tools/run_e2e.sh                 # whole suite
#   tools/run_e2e.sh -p 'test_mock*' # extra args go to unittest discover
# Safety: the app runs through tools/run_web.sh (127.0.0.1 only) with a fresh temporary SPE_DATA_DIR; data/user/ is
# never used. Its file hashes are compared before and after the run (contents are not read or printed).
# Artifacts (screenshots, failure traces, console/network logs): docs/completion/browser/
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PY="$REPO/.venv-web/bin/python"
LIBS="$HOME/.cache/spe-browser-libs/root/usr/lib/x86_64-linux-gnu"
OUT="$REPO/docs/completion/browser"
[ -x "$PY" ] || { echo "missing $PY (see docs/completion/browser-test-report.md)"; exit 2; }
[ -d "$LIBS" ] && export LD_LIBRARY_PATH="$LIBS${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
mkdir -p "$OUT/logs"
rm -f "$OUT"/FAIL-* "$OUT"/logs/*.log  # artifacts of earlier runs
: > "$OUT/logs/console-and-network.log"

hash_user() {  # sha256 of every file under data/user (names + digests only)
  if [ -d "$REPO/data/user" ]; then (cd "$REPO/data/user" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum); fi
}
BEFORE="$(hash_user)"

DATA="$(mktemp -d -t spe-e2e-main-XXXXXX)"
PORT="$("$PY" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
LOG="$OUT/logs/run_e2e-server-$PORT.log"
SPE_DATA_DIR="$DATA" setsid "$REPO/tools/run_web.sh" --server.port "$PORT" --server.fileWatcherType none >"$LOG" 2>&1 &
SERVER=$!
cleanup() {
  kill -TERM -- "-$SERVER" 2>/dev/null || kill -TERM "$SERVER" 2>/dev/null
  wait "$SERVER" 2>/dev/null
  rm -rf "$DATA"
}
trap cleanup EXIT

ok=""
for _ in $(seq 1 240); do  # up to 120 s for the server to answer its health endpoint
  if curl -fsS "http://127.0.0.1:$PORT/_stcore/health" >/dev/null 2>&1; then ok=1; break; fi
  kill -0 "$SERVER" 2>/dev/null || break
  sleep 0.5
done
[ -n "$ok" ] || { echo "server did not start; see $LOG"; exit 3; }
echo "app: http://127.0.0.1:$PORT/  SPE_DATA_DIR=$DATA"

RUN_DIR="$(mktemp -d -t spe-e2e-cwd-XXXXXX)"  # run from a temp cwd: relative data paths never hit the repo
# ADVS4R-02: under the release gates (SPE_GATE_RESULTS set by tools/fast_suite.py gates) the same full discovery runs
# through the gate runner, which records every test's outcome so a run that executed nothing cannot pass
if [ -n "${SPE_GATE_RESULTS:-}" ]; then
  RUNNER=("$PY" "$REPO/tools/fast_suite.py" _gate --start "$REPO/tests_e2e" --top "$REPO" --results "$SPE_GATE_RESULTS" --verbosity 2)
else
  RUNNER=("$PY" -m unittest discover -s "$REPO/tests_e2e" -t "$REPO" -v)
fi
(cd "$RUN_DIR" && SPE_E2E_URL="http://127.0.0.1:$PORT/" SPE_E2E_DATA_DIR="$DATA" \
  "${RUNNER[@]}" "$@") 2>&1 | tee "$OUT/logs/unittest.log"
status=${PIPESTATUS[0]}
rmdir "$RUN_DIR" 2>/dev/null

AFTER="$(hash_user)"
if [ "$BEFORE" != "$AFTER" ]; then
  echo "FAIL: data/user changed during the run"; status=4
else
  echo "data/user unchanged: $(printf '%s\n' "$BEFORE" | grep -c . ) file(s), sha256 identical before and after"
fi
exit "$status"
