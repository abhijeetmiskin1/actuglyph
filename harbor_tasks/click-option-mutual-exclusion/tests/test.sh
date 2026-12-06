#!/usr/bin/env bash
set -uo pipefail

# Harbor v0.25.0 verifier entrypoint.
# Supports both container runtime (/workspace/click, /tests, /logs/verifier)
# and local isolated worktree overrides via CLICK_REPO_DIR / TESTS_DIR / VERIFIER_LOG_DIR.

REPO_DIR="${CLICK_REPO_DIR:-/workspace/click}"
TESTS_DIR="${TESTS_DIR:-/tests}"
LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
PYTHON_BIN="${CLICK_PYTHON_BIN:-python3}"

mkdir -p "$LOG_DIR"

export PYTHONPATH="$REPO_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

F2P_STATUS=1
P2P_STATUS=1

echo "=== Running Fail-to-Pass feature tests (click-option-mutual-exclusion) ==="
if "$PYTHON_BIN" -m pytest -q "$TESTS_DIR/test_outputs.py"; then
  F2P_STATUS=0
fi

echo "=== Running Pass-to-Pass Click regression tests ==="
if (cd "$REPO_DIR" && "$PYTHON_BIN" -m pytest -q tests/test_options.py tests/test_parser.py); then
  P2P_STATUS=0
fi

if [ "$F2P_STATUS" -eq 0 ] && [ "$P2P_STATUS" -eq 0 ]; then
  echo 1 > "$LOG_DIR/reward.txt"
  cat > "$LOG_DIR/reward.json" <<EOF
{"reward": 1.0, "fail_to_pass": 1.0, "pass_to_pass": 1.0}
EOF
  exit 0
else
  echo 0 > "$LOG_DIR/reward.txt"
  cat > "$LOG_DIR/reward.json" <<EOF
{"reward": 0.0, "fail_to_pass": $([ "$F2P_STATUS" -eq 0 ] && echo 1.0 || echo 0.0), "pass_to_pass": $([ "$P2P_STATUS" -eq 0 ] && echo 1.0 || echo 0.0)}
EOF
  exit 0
fi
