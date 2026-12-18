#!/usr/bin/env sh
# Usage: scripts/metrics.sh booking_legacy.py   |   scripts/metrics.sh booking_v2
# Prints: ruff warnings (E,F,I,UP,B,SIM,C90), max cyclomatic complexity (radon), module count.
set -eu
TARGET="${*:-.}"
if [ -n "${PYTHON:-}" ]; then PY="$PYTHON"
elif [ -x ".venv/bin/python" ]; then PY=".venv/bin/python"
elif [ -x ".venv/Scripts/python.exe" ]; then PY=".venv/Scripts/python.exe"
elif python3 -c "" >/dev/null 2>&1; then PY="python3"
else PY="python"; fi

echo "== ruff ($TARGET)"
"$PY" -m ruff check $TARGET --output-format concise | grep -E "^(Found|All checks)"

echo "== radon cc"
"$PY" -m radon cc -s -a $TARGET | tail -n 1
"$PY" -m radon cc -j $TARGET | "$PY" -c '
import json, sys
blocks = []
for items in json.load(sys.stdin).values():
    for b in items:
        blocks += b.get("methods", []) if b["type"] == "class" else [b]
print("max CC:", max(b["complexity"] for b in blocks))
'

echo "== modules"
find $TARGET -name "*.py" ! -name "__init__.py" | wc -l
