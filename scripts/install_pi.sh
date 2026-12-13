#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this script with sudo on the Raspberry Pi." >&2
  exit 1
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INSTALL_DIR="${INSTALL_DIR:-/opt/kalfiz-major-image}"
MEDIA_DIR="${MEDIA_DIR:-/var/lib/kalfiz-major-image/media}"
ENV_TARGET="/etc/default/kalfiz-major-image"
HOSTNAME_VALUE="${1:-${KALFIZ_DEVICE_HOSTNAME:-kalfiz}}"
PI_USER="${SUDO_USER:-${USER:-pi}}"
WHEEL_PATH="$(find "${ROOT_DIR}/dist" -maxdepth 1 -name 'kalfiz_major_image-*.whl' | head -n 1)"

upsert_env_var() {
  local key="$1"
  local value="$2"
  local file="$3"

  if grep -q "^${key}=" "${file}"; then
    sed -i "s|^${key}=.*|${key}=${value}|" "${file}"
  else
    printf "%s=%s\n" "${key}" "${value}" >> "${file}"
  fi
}

echo "Installing Kalfiz Major Image into ${INSTALL_DIR}"

if [[ -z "${WHEEL_PATH}" ]]; then
  echo "Release wheel not found in ${ROOT_DIR}/dist. Use the GitHub release bundle or build the backend artifact first." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y \
  avahi-daemon \
  chromium \
  curl \
  dnsmasq-base \
  network-manager \
  python3-venv

mkdir -p "$(dirname "${INSTALL_DIR}")"
mkdir -p "${INSTALL_DIR}"
cp -a "${ROOT_DIR}/scripts" "${INSTALL_DIR}/"
cp -a "${ROOT_DIR}/systemd" "${INSTALL_DIR}/"
cp -a "${ROOT_DIR}/config" "${INSTALL_DIR}/"
mkdir -p "${INSTALL_DIR}/dist"
install -m 0644 "${WHEEL_PATH}" "${INSTALL_DIR}/dist/$(basename "${WHEEL_PATH}")"
if [[ -f "${ROOT_DIR}/VERSION" ]]; then
  install -m 0644 "${ROOT_DIR}/VERSION" "${INSTALL_DIR}/VERSION"
fi

chown -R root:root "${INSTALL_DIR}"
chmod +x "${INSTALL_DIR}"/scripts/*.sh
mkdir -p "${MEDIA_DIR}"

if [[ ! -f "${ENV_TARGET}" ]]; then
  install -D -m 0600 "${INSTALL_DIR}/config/kalfiz-major-image.env.sample" "${ENV_TARGET}"
else
  echo "Keeping existing ${ENV_TARGET}"
fi

upsert_env_var "KALFIZ_DEVICE_HOSTNAME" "${HOSTNAME_VALUE}" "${ENV_TARGET}"
upsert_env_var "KALFIZ_MEDIA_ROOT" "${MEDIA_DIR}" "${ENV_TARGET}"

chmod 0600 "${ENV_TARGET}"
upsert_env_var "KALFIZ_RUNTIME_MODE" "auto" "${ENV_TARGET}"
if ! grep -q '^KALFIZ_HOTSPOT_PASSWORD=.' "$ENV_TARGET" || grep -qx 'KALFIZ_HOTSPOT_PASSWORD=battlemap123' "$ENV_TARGET"; then
  upsert_env_var KALFIZ_HOTSPOT_PASSWORD "$(python3 -c 'import secrets; print(secrets.token_hex(8))')" "$ENV_TARGET"
fi

python3 -m venv "${INSTALL_DIR}/.venv"
source "${INSTALL_DIR}/.venv/bin/activate"
python -m pip install --upgrade pip
python -m pip install "${INSTALL_DIR}/dist/$(basename "${WHEEL_PATH}")"

# Retire the old boot selector and root-owned Chromium launchers on upgrade.
for unit in kalfiz-boot kalfiz-kiosk kalfiz-provision-hotspot kalfiz-provision-kiosk; do
  if [[ -f "/etc/systemd/system/$unit.service" ]]; then
    systemctl disable --now "$unit.service"
    rm -f "/etc/systemd/system/$unit.service"
  fi
done

for service_file in "${ROOT_DIR}"/systemd/*.service; do
  install -m 0644 "${service_file}" /etc/systemd/system/
done

"${INSTALL_DIR}/scripts/setup_mdns.sh" "${HOSTNAME_VALUE}"

# Only the public display URL belongs in the graphical session.
kiosk_url="$(sed -n 's/^KALFIZ_KIOSK_URL=//p' "$ENV_TARGET")"
install -d /etc/xdg/autostart
cat > /etc/xdg/autostart/kalfiz-kiosk.desktop <<EOF
[Desktop Entry]
Type=Application
Name=Kalfiz's Major Image
Exec=env KALFIZ_KIOSK_URL=$kiosk_url ${INSTALL_DIR}/scripts/start_kiosk.sh
EOF

systemctl daemon-reload
systemctl enable NetworkManager avahi-daemon kalfiz-app.service
systemctl restart NetworkManager
systemctl restart avahi-daemon

if id -u "${PI_USER}" >/dev/null 2>&1; then
  chown -R "${PI_USER}:${PI_USER}" "${MEDIA_DIR}"
fi

echo
echo "Install complete."
echo "Edit ${ENV_TARGET} if you want to change ports, hotspot credentials, or hostname."
echo "Uploaded media will be stored at ${MEDIA_DIR} so it can remain on the Pi after an app uninstall."
echo "Reboot the Pi, then open http://${HOSTNAME_VALUE}.local:8000/control from another device on the same WiFi."
