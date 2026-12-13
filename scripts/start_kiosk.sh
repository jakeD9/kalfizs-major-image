#!/usr/bin/env bash
set -euo pipefail

# Run inside the logged-in desktop session so Chromium inherits Wayland/X11.
DISPLAY_URL="${KALFIZ_KIOSK_URL:-http://127.0.0.1:8000/display}"
CHROMIUM_BIN="${CHROMIUM_BIN:-chromium}"
if ! command -v "$CHROMIUM_BIN" >/dev/null; then
  CHROMIUM_BIN=chromium-browser
fi

until curl -fsS --max-time 3 "$DISPLAY_URL" >/dev/null 2>&1; do
  [[ -x "$0" ]] || exit 0
  sleep 2
done
while [[ -x "$0" ]]; do
  "$CHROMIUM_BIN" --kiosk --incognito --no-first-run \
    --user-data-dir="${XDG_RUNTIME_DIR:-$HOME/.cache}/kalfiz-chromium" \
    --disable-infobars --disable-session-crashed-bubble --noerrdialogs "$DISPLAY_URL" || true
  sleep 3
done
