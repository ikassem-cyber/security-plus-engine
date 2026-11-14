#!/usr/bin/env bash
# Regenerate every committed report that a freshness test compares (run after installing a content batch).
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
for t in content_audit content_backlog coverage_matrix acronym_coverage; do python3 "tools/$t.py" > /dev/null; done
echo "reports regenerated"
