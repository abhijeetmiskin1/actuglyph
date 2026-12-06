#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

HOST="${ACTUGLYPH_HOST:-127.0.0.1}"
PORT="${ACTUGLYPH_PORT:-8000}"

echo "============================================================"
echo "  ActuGlyph v3.2.0 — Physical Intelligence & VLA Safety Studio"
echo "  Studio UI : http://${HOST}:${PORT}"
echo "  API Docs  : http://${HOST}:${PORT}/docs"
echo "  Press Ctrl+C to stop cleanly."
echo "============================================================"

exec .venv/bin/uvicorn actuglyph.api.app:app --host "$HOST" --port "$PORT"
