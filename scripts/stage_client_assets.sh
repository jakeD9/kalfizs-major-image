#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLIENT_DIST_DIR="${ROOT_DIR}/client/dist"
TARGET_DIR="${ROOT_DIR}/api/src/static/client"

if [[ ! -d "${CLIENT_DIST_DIR}" ]]; then
  echo "Client dist directory not found at ${CLIENT_DIST_DIR}. Run the frontend build first." >&2
  exit 1
fi

find "${TARGET_DIR}" -mindepth 1 ! -name '.gitkeep' -exec rm -rf {} +
cp -a "${CLIENT_DIST_DIR}/." "${TARGET_DIR}/"
