#!/usr/bin/env bash
set -euo pipefail
trap 'echo "FAIL $SCENARIO at line $LINENO: $BASH_COMMAND" >&2' ERR
app=/opt/kalfiz-major-image
config=/etc/default/kalfiz-major-image
media=/var/lib/kalfiz-major-image/media
unit=/etc/systemd/system/kalfiz-app.service
enabled=/etc/systemd/system/multi-user.target.wants/kalfiz-app.service
desktop=/etc/xdg/autostart/kalfiz-kiosk.desktop
runtime=/run/kalfiz-major-image
hotspot=/run/NetworkManager/system-connections/Kalfiz-Setup-AP.nmconnection

[[ ! -e "$app" && ! -e "$config" && ! -e "$unit" && ! -e "$media" ]]
./bundle/scripts/install_pi.sh tower
cmp bundle/VERSION "$app/VERSION"
cmp bundle/systemd/kalfiz-app.service "$unit"
[[ "$enabled" -ef "$unit" && -x "$app/.venv/bin/kalfiz-major-image" ]]
[[ -d "$media" && $(stat -c %a "$config") == 600 ]]
grep -qx 'tower' /tmp/requested-hostname
grep -qx 'KALFIZ_DEVICE_HOSTNAME=tower' "$config"
grep -Eq '^KALFIZ_HOTSPOT_PASSWORD=[0-9a-f]{16}$' "$config"
grep -Fxq "Exec=env KALFIZ_KIOSK_URL=http://127.0.0.1:8000/display $app/scripts/start_kiosk.sh" "$desktop"
grep -Fxq "EnvironmentFile=-$config" "$unit"
grep -Fxq "WorkingDirectory=$app" "$unit"
echo "PASS $SCENARIO — install"

# Stand in for systemd at boot. Only the hotspot address needs a loopback override.
mkdir -p "$runtime"
(
  cd "$app"
  set -a
  source "$config"
  export KALFIZ_HOTSPOT_ADDRESS=http://127.0.0.1:8000/provision
  exec "$(sed -n 's/^ExecStart=//p' "$unit")"
) > /tmp/app.log 2>&1 &
pid=$!
echo "$pid" > /tmp/kalfiz.pid
python -u walkthrough.py || { cat /tmp/app.log; exit 1; }
[[ -s "$media/tower.png" ]]
if [[ "$SCENARIO" != saved ]]; then
  [[ -f "$hotspot" ]]
fi
sha256sum "$config" "$media/tower.png" > /tmp/preserved
if [[ "$SCENARIO" == retry ]]; then
  sha256sum /etc/NetworkManager/system-connections/Kalfiz-*.nmconnection >> /tmp/preserved
fi

"$app/scripts/uninstall_pi.sh"
for path in "$app" "$unit" "$enabled" "$desktop" "$runtime" "$hotspot"; do
  [[ ! -e "$path" && ! -L "$path" ]]
done
for _ in {1..50}; do
  if ! kill -0 "$pid" 2>/dev/null; then break; fi
  sleep 0.1
done
[[ ! -e /proc/$pid ]]
sha256sum -c /tmp/preserved
echo "PASS $SCENARIO — uninstall and preservation"
