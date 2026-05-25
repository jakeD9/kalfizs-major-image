#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TAG="${1:?Usage: ./scripts/build_release_bundle.sh <tag>}"
WHEEL_PATH="$(find "${ROOT_DIR}/api/dist" -maxdepth 1 -name 'kalfiz_major_image-*.whl' | head -n 1)"
BUILD_DIR="${ROOT_DIR}/build/release"
BUNDLE_DIR="${BUILD_DIR}/bundle"
ARCHIVE_NAME="kalfiz-major-image-${TAG}-pi.tar.gz"

if [[ -z "${WHEEL_PATH}" ]]; then
  echo "Backend wheel not found in api/dist. Build the backend artifact first." >&2
  exit 1
fi

rm -rf "${BUNDLE_DIR}"
mkdir -p "${BUNDLE_DIR}/dist"

install -m 0644 "${WHEEL_PATH}" "${BUNDLE_DIR}/dist/$(basename "${WHEEL_PATH}")"
cp -a "${ROOT_DIR}/scripts" "${BUNDLE_DIR}/"
cp -a "${ROOT_DIR}/systemd" "${BUNDLE_DIR}/"
cp -a "${ROOT_DIR}/config" "${BUNDLE_DIR}/"
printf "%s\n" "${TAG}" > "${BUNDLE_DIR}/VERSION"

mkdir -p "${BUILD_DIR}"
tar -czf "${BUILD_DIR}/${ARCHIVE_NAME}" -C "${BUNDLE_DIR}" .
(
  cd "${BUILD_DIR}"
  sha256sum "${ARCHIVE_NAME}" > "${ARCHIVE_NAME}.sha256"
)
