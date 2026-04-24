#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="$ROOT_DIR/user_demo.sh"

if [[ ! -x "$TARGET" ]]; then
  echo "[ERROR] Missing executable: $TARGET"
  echo "Run: chmod +x user_demo.sh"
  exit 1
fi

echo "[INFO] 'instructor_demo.sh' is deprecated. Redirecting to 'user_demo.sh'."
exec "$TARGET" "$@"
