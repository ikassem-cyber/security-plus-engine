#!/usr/bin/env bash
# Local-only launcher for the Streamlit study app (final run, finding WA-06 / CS-14).
# Always runs from the repository root and passes the safe settings explicitly, so the server binds to 127.0.0.1
# and sends no usage telemetry even if .streamlit/config.toml is not picked up. Extra args go to streamlit.
#   tools/run_web.sh                          # your real study history (data/user/, relative to the repo root)
#   SPE_DATA_DIR="$(mktemp -d)" tools/run_web.sh   # a throwaway synthetic learner
set -euo pipefail
cd "$(dirname "$0")/.."
exec .venv-web/bin/streamlit run src/security_plus_engine/web_app.py \
  --server.address 127.0.0.1 --server.headless true --browser.gatherUsageStats false "$@"
