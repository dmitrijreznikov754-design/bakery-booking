#!/usr/bin/env sh
# Installs .git/hooks/pre-commit: blocks the commit on ruff / ruff format / pytest failures.
set -eu

ROOT="$(git rev-parse --show-toplevel)"
HOOK="$ROOT/.git/hooks/pre-commit"

cat > "$HOOK" <<'HOOK_EOF'
#!/usr/bin/env sh
set -eu
cd "$(git rev-parse --show-toplevel)"
if [ -x ".venv/bin/python" ]; then PY=".venv/bin/python"
elif [ -x ".venv/Scripts/python.exe" ]; then PY=".venv/Scripts/python.exe"
elif python3 -c "" >/dev/null 2>&1; then PY="python3"
else PY="python"; fi

echo "[pre-commit] 1/3 ruff check";          "$PY" -m ruff check .          || { echo "BLOCKED: ruff check failed"; exit 1; }
echo "[pre-commit] 2/3 ruff format --check"; "$PY" -m ruff format --check . || { echo "BLOCKED: formatting (run: ruff format .)"; exit 1; }
echo "[pre-commit] 3/3 pytest (unit)";       "$PY" -m pytest -q -m "not e2e" || { echo "BLOCKED: tests failed"; exit 1; }
echo "[pre-commit] OK"
HOOK_EOF

chmod +x "$HOOK"
echo "Installed $HOOK"
