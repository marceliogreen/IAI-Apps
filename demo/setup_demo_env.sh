#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -d ".venv" ]]; then
  python3 -m venv .venv
fi

"$ROOT_DIR/.venv/bin/python" -m pip install --upgrade pip
"$ROOT_DIR/.venv/bin/python" -m pip install numpy matplotlib tqdm streamlit

echo "Environment ready."
echo "Run: demo/run_demo.sh"
echo "Fast fallback: demo/run_demo_fast.sh"
echo "Streamlit UI: demo/run_streamlit.sh"
