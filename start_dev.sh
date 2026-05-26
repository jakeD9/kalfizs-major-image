#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="${ROOT_DIR}/.venv/bin/python"
CLIENT_DIR="${ROOT_DIR}/client"
MODE="${1:-}"
APP_PORT="8010"
CLIENT_HOST="${KALFIZ_CLIENT_DEV_HOST:-127.0.0.1}"
CLIENT_PORT="${KALFIZ_CLIENT_DEV_PORT:-5173}"
CLIENT_DEV_URL_DEFAULT="${KALFIZ_CLIENT_DEV_SERVER_URL:-http://${CLIENT_HOST}:${CLIENT_PORT}}"

usage() {
  cat <<'EOF'
Usage:
  ./start_dev.sh
  ./start_dev.sh api
  ./start_dev.sh client

Starts local development services for Kalfiz.
EOF
}

ensure_backend_ready() {
  if [[ ! -x "${VENV_PYTHON}" ]]; then
    echo "Virtual environment not found at ${ROOT_DIR}/.venv. Create it and install the backend first:" >&2
    echo "  uv venv && source .venv/bin/activate && uv pip install -e './api[dev]'" >&2
    exit 1
  fi
}

ensure_client_ready() {
  cd "${CLIENT_DIR}"
  corepack enable
  if [[ ! -d "${CLIENT_DIR}/node_modules" ]]; then
    yarn install
  fi
}

start_api() {
  ensure_backend_ready
  export KALFIZ_CLIENT_DEV_SERVER_URL="${CLIENT_DEV_URL_DEFAULT}"
  echo "Starting API on http://127.0.0.1:${APP_PORT}"
  echo "Using client dev server: ${KALFIZ_CLIENT_DEV_SERVER_URL}"
  cd "${ROOT_DIR}/api"
  exec "${VENV_PYTHON}" -m uvicorn src.app:app --reload --host 0.0.0.0 --port "${APP_PORT}"
}

start_client() {
  ensure_client_ready
  echo "Starting client on ${CLIENT_DEV_URL_DEFAULT}"
  exec yarn dev --host "${CLIENT_HOST}" --port "${CLIENT_PORT}"
}

start_both() {
  ensure_backend_ready
  ensure_client_ready
  export KALFIZ_CLIENT_DEV_SERVER_URL="${CLIENT_DEV_URL_DEFAULT}"
  echo "Starting API on http://127.0.0.1:${APP_PORT}"
  echo "Starting client on ${CLIENT_DEV_URL_DEFAULT}"
  echo "Open http://127.0.0.1:${APP_PORT}/control"

  cleanup() {
    if [[ -n "${API_PID:-}" ]]; then
      kill "${API_PID}" 2>/dev/null || true
    fi
    if [[ -n "${CLIENT_PID:-}" ]]; then
      kill "${CLIENT_PID}" 2>/dev/null || true
    fi
  }

  trap cleanup EXIT INT TERM

  (
    cd "${ROOT_DIR}/client"
    exec yarn dev --host "${CLIENT_HOST}" --port "${CLIENT_PORT}"
  ) &
  CLIENT_PID=$!

  (
    cd "${ROOT_DIR}/api"
    exec "${VENV_PYTHON}" -m uvicorn src.app:app --reload --host 0.0.0.0 --port "${APP_PORT}"
  ) &
  API_PID=$!

  wait "${CLIENT_PID}" "${API_PID}"
}

case "${MODE}" in
  "")
    start_both
    ;;
  api)
    start_api
    ;;
  client)
    start_client
    ;;
  -h|--help|help)
    usage
    ;;
  *)
    usage >&2
    exit 1
    ;;
esac
