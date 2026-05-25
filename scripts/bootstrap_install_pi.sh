#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this script with sudo on the Raspberry Pi." >&2
  exit 1
fi

REPO_SLUG="${1:-${KALFIZ_GITHUB_REPOSITORY:-}}"
REQUESTED_TAG="${2:-latest}"
HOSTNAME_VALUE="${3:-${KALFIZ_DEVICE_HOSTNAME:-kalfiz}}"

if [[ -z "${REPO_SLUG}" ]]; then
  echo "Usage: sudo ./bootstrap_install_pi.sh <owner/repo> [tag|latest] [hostname]" >&2
  exit 1
fi

resolve_tag() {
  local repo_slug="$1"
  if [[ "${REQUESTED_TAG}" != "latest" ]]; then
    printf "%s\n" "${REQUESTED_TAG}"
    return
  fi

  python3 - <<'PY' "${repo_slug}"
import json
import sys
from urllib.request import urlopen

repo = sys.argv[1]
with urlopen(f"https://api.github.com/repos/{repo}/releases/latest") as response:
    payload = json.load(response)
print(payload["tag_name"])
PY
}

TAG="$(resolve_tag "${REPO_SLUG}")"
ASSET_BASE="kalfiz-major-image-${TAG}-pi"
ARCHIVE_NAME="${ASSET_BASE}.tar.gz"
CHECKSUM_NAME="${ARCHIVE_NAME}.sha256"
RELEASE_URL="https://github.com/${REPO_SLUG}/releases/download/${TAG}"
TMP_DIR="$(mktemp -d)"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

curl -fsSL "${RELEASE_URL}/${ARCHIVE_NAME}" -o "${TMP_DIR}/${ARCHIVE_NAME}"
curl -fsSL "${RELEASE_URL}/${CHECKSUM_NAME}" -o "${TMP_DIR}/${CHECKSUM_NAME}"

(
  cd "${TMP_DIR}"
  sha256sum -c "${CHECKSUM_NAME}"
)

tar -xzf "${TMP_DIR}/${ARCHIVE_NAME}" -C "${TMP_DIR}"
"${TMP_DIR}/scripts/install_pi.sh" "${HOSTNAME_VALUE}"
