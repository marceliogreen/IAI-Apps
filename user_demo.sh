#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRONTEND_URL="http://127.0.0.1:5173"
BACKEND_URL="http://127.0.0.1:8000"
HEALTH_URL="$BACKEND_URL/api/health"

usage() {
  cat <<'EOF'
Usage: ./user_demo.sh [command] [--open]

Commands:
  up       Build + start stack, wait for readiness, run checks (default)
  down     Stop and remove stack
  restart  Rebuild and restart stack, then run checks
  status   Show container status
  logs     Tail backend + frontend logs
  test     Run health/frontend/websocket checks only

Options:
  --open   Open frontend in browser after successful checks

Examples:
  ./user_demo.sh
  ./user_demo.sh up --open
  ./user_demo.sh restart --open
  ./user_demo.sh logs
EOF
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "[ERROR] Missing required command: $1"
    exit 1
  fi
}

wait_for_url() {
  local url="$1"
  local label="$2"
  local attempts="${3:-60}"
  local sleep_secs="${4:-1}"

  echo "[WAIT] $label -> $url"
  for _ in $(seq 1 "$attempts"); do
    if curl -fsS "$url" >/dev/null 2>&1; then
      echo "[OK] $label is reachable"
      return 0
    fi
    sleep "$sleep_secs"
  done

  echo "[ERROR] Timed out waiting for $label"
  return 1
}

run_websocket_check() {
  local pybin="$ROOT_DIR/.venv/bin/python"

  if [[ ! -x "$pybin" ]]; then
    echo "[WARN] Skipping websocket test: missing $pybin"
    return 0
  fi

  if ! "$pybin" -c "import websockets" >/dev/null 2>&1; then
    echo "[WARN] Skipping websocket test: Python package 'websockets' not installed in .venv"
    echo "       Install with: $pybin -m pip install websockets"
    return 0
  fi

  echo "[CHECK] WebSocket attack stream"
  "$pybin" - <<'PY'
import asyncio
import json
import websockets

async def main():
    uri = "ws://127.0.0.1:8000/api/ws/attack"
    req = {
        "placement": {"x": 10, "y": 10, "height_m": 30},
        "generations": 5,
        "population": 3,
    }
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps(req))
        generation_count = 0
        complete = None
        async for msg in ws:
            data = json.loads(msg)
            if data.get("type") == "generation":
                generation_count += 1
            if data.get("type") == "complete":
                complete = data
                break

    result = {
        "generation_messages": generation_count,
        "complete_received": complete is not None,
        "final_generations_run": (complete or {}).get("result", {}).get("generations_run"),
    }
    ok = (
        result["complete_received"]
        and result["generation_messages"] > 0
        and result["final_generations_run"] is not None
    )
    print("[OK]" if ok else "[ERROR]", json.dumps(result))
    if not ok:
        raise SystemExit(1)

asyncio.run(main())
PY
}

run_checks() {
  wait_for_url "$FRONTEND_URL" "frontend"
  wait_for_url "$HEALTH_URL" "backend health"

  echo "[CHECK] Backend health payload"
  curl -fsS "$HEALTH_URL"
  echo

  echo "[CHECK] Frontend headers"
  curl -sSI "$FRONTEND_URL" | head -n 5

  run_websocket_check

  echo
  echo "[READY] Demo stack is up"
  echo "  Frontend: $FRONTEND_URL"
  echo "  Backend:  $BACKEND_URL"
  echo "  API Docs: $BACKEND_URL/docs"
}

open_browser() {
  if [[ "${OPEN_BROWSER}" != "true" ]]; then
    return 0
  fi

  if command -v open >/dev/null 2>&1; then
    open "$FRONTEND_URL" >/dev/null 2>&1 || true
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$FRONTEND_URL" >/dev/null 2>&1 || true
  fi
}

require_cmd docker
require_cmd curl

OPEN_BROWSER="false"
CMD="up"

for arg in "$@"; do
  case "$arg" in
    up|down|restart|status|logs|test)
      CMD="$arg"
      ;;
    --open)
      OPEN_BROWSER="true"
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "[ERROR] Unknown argument: $arg"
      usage
      exit 1
      ;;
  esac
done

cd "$ROOT_DIR"

case "$CMD" in
  up)
    echo "[RUN] docker compose up --build -d"
    docker compose up --build -d
    run_checks
    open_browser
    ;;
  down)
    echo "[RUN] docker compose down"
    docker compose down
    ;;
  restart)
    echo "[RUN] docker compose down -v --remove-orphans"
    docker compose down -v --remove-orphans
    echo "[RUN] docker compose up --build -d"
    docker compose up --build -d
    run_checks
    open_browser
    ;;
  status)
    docker compose ps
    ;;
  logs)
    docker compose logs -f --tail=100 backend frontend
    ;;
  test)
    run_checks
    ;;
  *)
    usage
    exit 1
    ;;
esac