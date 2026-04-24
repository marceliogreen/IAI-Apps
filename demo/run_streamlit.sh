#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="$ROOT_DIR/.venv/bin/python"

if [[ ! -x "$PYTHON_BIN" ]]; then
  echo "Missing virtual environment python at: $PYTHON_BIN"
  echo "Create it first: python3 -m venv .venv"
  exit 1
fi

cd "$ROOT_DIR"
"$PYTHON_BIN" -m streamlit run demo_streamlit.py
