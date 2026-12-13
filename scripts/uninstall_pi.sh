#!/usr/bin/env bash
set -euo pipefail

if [[ "$EUID" -ne 0 ]]; then
  echo "Run this script with sudo on the Raspberry Pi." >&2
  exit 1
fi

INSTALL_DIR="$(realpath -m "${INSTALL_DIR:-/opt/kalfiz-major-image}")"
ENV_TARGET="/etc/default/kalfiz-major-image"
MEDIA_ROOT="/var/lib/kalfiz-major-image/media"
if [[ -f "$ENV_TARGET" ]]; then
  configured="$(sed -n 's/^KALFIZ_MEDIA_ROOT=//p' "$ENV_TARGET" | tail -1)"
  MEDIA_ROOT="${configured:-$MEDIA_ROOT}"
fi

# Validate before stopping anything. Never recursively remove an arbitrary override.
if [[ "$INSTALL_DIR" == / || ( -e "$INSTALL_DIR" && ! -f "$INSTALL_DIR/.venv/bin/kalfiz-major-image" ) ]]; then
  echo "Refusing to remove an unrecognized installation at $INSTALL_DIR." >&2
  exit 1
fi
if [[ "$MEDIA_ROOT" != /* ]]; then
  echo "Set KALFIZ_MEDIA_ROOT to an absolute path in $ENV_TARGET before uninstalling." >&2
  exit 1
fi
MEDIA_ROOT="$(realpath -m "$MEDIA_ROOT")"
if [[ "$MEDIA_ROOT" == "$INSTALL_DIR" || "$MEDIA_ROOT" == "$INSTALL_DIR/"* ]]; then
  echo "Move the media outside $INSTALL_DIR and update KALFIZ_MEDIA_ROOT before uninstalling." >&2
  exit 1
fi

echo "Uninstalling Kalfiz Major Image from $INSTALL_DIR"
rm -f /etc/xdg/autostart/kalfiz-kiosk.desktop

# Include the boot selector and kiosk services shipped before v0.3.5.
for unit in kalfiz-boot kalfiz-kiosk kalfiz-provision-kiosk kalfiz-provision-hotspot kalfiz-app; do
  file="/etc/systemd/system/$unit.service"
  if [[ -f "$file" ]]; then
    systemctl disable --now "$unit.service"
    rm -f "$file"
  fi
done
systemctl daemon-reload

rm -rf -- /run/kalfiz-major-image "$INSTALL_DIR"
echo "Removed Kalfiz. Close the kiosk window if it is still open."
echo "Preserved media and configuration at $MEDIA_ROOT and $ENV_TARGET."

# Disconnect last in case the caller is using SSH over the setup hotspot.
if command -v nmcli >/dev/null && nmcli connection show id Kalfiz-Setup-AP >/dev/null 2>&1; then
  nmcli connection delete id Kalfiz-Setup-AP
fi
