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
  chromium-browser \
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

chmod +x "${INSTALL_DIR}"/scripts/*.sh
mkdir -p "${MEDIA_DIR}"

if [[ ! -f "${ENV_TARGET}" ]]; then
  install -D -m 0644 "${INSTALL_DIR}/config/kalfiz-major-image.env.sample" "${ENV_TARGET}"
else
  echo "Keeping existing ${ENV_TARGET}"
fi

upsert_env_var "KALFIZ_DEVICE_HOSTNAME" "${HOSTNAME_VALUE}" "${ENV_TARGET}"
upsert_env_var "KALFIZ_MEDIA_ROOT" "${MEDIA_DIR}" "${ENV_TARGET}"

python3 -m venv "${INSTALL_DIR}/.venv"
source "${INSTALL_DIR}/.venv/bin/activate"
python -m pip install --upgrade pip
python -m pip install "${INSTALL_DIR}/dist/$(basename "${WHEEL_PATH}")"

for service_file in "${INSTALL_DIR}"/systemd/*.service; do
  install -m 0644 "${service_file}" /etc/systemd/system/
done

"${INSTALL_DIR}/scripts/setup_mdns.sh" "${HOSTNAME_VALUE}"

systemctl daemon-reload
systemctl enable NetworkManager avahi-daemon kalfiz-boot.service
systemctl restart NetworkManager
systemctl restart avahi-daemon

if id -u "${PI_USER}" >/dev/null 2>&1; then
  chown -R "${PI_USER}:${PI_USER}" "${INSTALL_DIR}"
  chown -R "${PI_USER}:${PI_USER}" "${MEDIA_DIR}"
fi

echo
echo "Install complete."
echo "Edit ${ENV_TARGET} if you want to change ports, hotspot credentials, or hostname."
echo "Uploaded media will be stored at ${MEDIA_DIR} so it can remain on the Pi after an app uninstall."
echo "Reboot the Pi, then open http://${HOSTNAME_VALUE}.local:8000/control from another device on the same WiFi."
