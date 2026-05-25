#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="${ROOT_DIR}/.venv/bin/python"
CLIENT_DIR="${ROOT_DIR}/client"
MODE="${1:-}"
CLIENT_DEV_URL_DEFAULT="http://127.0.0.1:5173"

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
  export KALFIZ_CLIENT_DEV_SERVER_URL="${KALFIZ_CLIENT_DEV_SERVER_URL:-${CLIENT_DEV_URL_DEFAULT}}"
  cd "${ROOT_DIR}/api"
  exec "${VENV_PYTHON}" -m uvicorn src.app:app --reload --host 0.0.0.0 --port 8000
}

start_client() {
  ensure_client_ready
  exec yarn dev --host 127.0.0.1 --port 5173
}

start_both() {
  ensure_backend_ready
  ensure_client_ready
  export KALFIZ_CLIENT_DEV_SERVER_URL="${KALFIZ_CLIENT_DEV_SERVER_URL:-${CLIENT_DEV_URL_DEFAULT}}"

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
    exec yarn dev --host 127.0.0.1 --port 5173
  ) &
  CLIENT_PID=$!

  (
    cd "${ROOT_DIR}/api"
    exec "${VENV_PYTHON}" -m uvicorn src.app:app --reload --host 0.0.0.0 --port 8000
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
