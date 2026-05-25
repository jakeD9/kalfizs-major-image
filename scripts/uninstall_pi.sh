#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this script with sudo on the Raspberry Pi." >&2
  exit 1
fi

INSTALL_DIR="${INSTALL_DIR:-/opt/kalfiz-major-image}"
ENV_TARGET="/etc/default/kalfiz-major-image"
DEFAULT_MEDIA_DIR="/var/lib/kalfiz-major-image/media"
MEDIA_ROOT="${DEFAULT_MEDIA_DIR}"
SERVICE_FILES=(
  kalfiz-app.service
  kalfiz-boot.service
  kalfiz-kiosk.service
  kalfiz-provision-hotspot.service
  kalfiz-provision-kiosk.service
)

if [[ -f "${ENV_TARGET}" ]]; then
  CONFIGURED_MEDIA_ROOT="$(awk -F= '/^KALFIZ_MEDIA_ROOT=/{print $2; exit}' "${ENV_TARGET}" || true)"
  if [[ -n "${CONFIGURED_MEDIA_ROOT}" ]]; then
    MEDIA_ROOT="${CONFIGURED_MEDIA_ROOT}"
  fi
fi

echo "Uninstalling Kalfiz Major Image from ${INSTALL_DIR}"

systemctl disable --now "${SERVICE_FILES[@]}" 2>/dev/null || true

for service_file in "${SERVICE_FILES[@]}"; do
  rm -f "/etc/systemd/system/${service_file}"
done

systemctl daemon-reload
systemctl reset-failed 2>/dev/null || true

rm -rf /run/kalfiz-major-image
rm -rf "${INSTALL_DIR}"

echo
echo "Uninstall complete."
echo "Preserved uploaded media at ${MEDIA_ROOT}"
echo "Preserved environment file at ${ENV_TARGET}"
echo "To remove those too, delete them manually after confirming you no longer need them."
