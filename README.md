# Kalfiz Major Image

Local-first Raspberry Pi battlemap display and media manager for tabletop play. The repo now has a split app layout:

- `/api` contains the FastAPI backend and packaged production server
- `/client` contains the Vue 3 + TypeScript frontend
- root `scripts/`, `systemd/`, and `config/` support Raspberry Pi deployment

## What is implemented

- FastAPI routes for:
  - `/control`
  - `/display`
  - `/provision`
  - `/api/*`
  - `/ws/display`
  - `/media/*`
- Vue-powered controller, display, and provisioning pages
- Disk-backed media library rooted at `KALFIZ_MEDIA_ROOT`
- In-memory display state with:
  - pending and active media
  - confirmation/apply flow
  - grid toggle, size, and offset
- A systemd service for FastAPI and NetworkManager setup, with Chromium launched by the desktop session
- GitHub Actions workflows for CI and release bundle publishing

## Project layout

```text
api/
  pyproject.toml
  src/
  tests/
client/
  package.json
  src/
config/
docs/
media/
scripts/
systemd/
```

The [architecture decision and roadmap](docs/adr/0001-local-first-battlemap-appliance.md) records the deployment model, phase acceptance checks and remaining WiFi provisioning work.

## Local development

### Backend

```bash
uv venv
source .venv/bin/activate
uv pip install -e './api[dev]'
```

Run the API from the repo root:

```bash
kalfiz-major-image
```

Or use the root helper:

```bash
./start_dev.sh api
```

### Frontend

The client is a separate Vite app:

```bash
cd client
corepack enable
yarn install
yarn dev
```

Or use the root helper:

```bash
./start_dev.sh client
```

To have FastAPI load the Vite dev server instead of packaged assets:

```bash
export KALFIZ_CLIENT_DEV_SERVER_URL=http://127.0.0.1:5173
```

If port `8000` is already in use, you can override the API port for local dev:

```bash
export KALFIZ_APP_PORT=8010
```

Then start the backend and open the backend port you chose, for example:

- `http://127.0.0.1:8000/control`
- `http://127.0.0.1:8000/display`
- `http://127.0.0.1:8000/provision`

To start both services together:

```bash
./start_dev.sh
```

### Tests

Backend:

```bash
cd api
pytest
```

Frontend:

```bash
cd client
yarn test
```

### Local Pi walkthrough

Run from the repository root with Docker running, ARM64 support, `uv`, and the client dependencies installed.

```bash
./tests/pi/run.sh
```

The script builds a local Pi release archive and verifies its checksum. Docker caches the ARM64 Debian Bookworm image layers, including Python 3.11, Chromium and the dependencies for offline installation. Each scenario gets a fresh container with no external network, host mounts or published ports. Docker removes it after the test.

Look for three `PASS` lines per scenario, nine in total. Each container runs all three stages in order.

1. **Install.** Run the bundled `install_pi.sh`. Check the version, virtual environment, configuration permissions, generated hotspot password, service registration and kiosk entry.
2. **Validate.** Launch the installed service command with its configuration. Playwright drives separate display and controller sessions, uploads a map, casts it and checks the 64-pixel grid on the live display.
3. **Uninstall.** Run the installed `uninstall_pi.sh`. Check that the process exits and the app, service, kiosk entry, runtime files and setup hotspot are gone. Compare checksums for the uploaded map, configuration and any WiFi profile created during setup.

The three network scenarios cover different paths through setup.

- **Retry** starts without known WiFi, checks the setup codes and signal bars, submits a bad password, then reconnects with the correct password.
- **Standalone** chooses **Play without WiFi** and checks that the controller opens.
- **Saved** starts with an existing connection and goes straight to **Ready to project**.

The container uses offline systemd unit registration and simulates service management, hostname changes and NetworkManager commands. Use a Pi to verify the GitHub bootstrap download, live package installation, reboot, desktop kiosk startup, real WiFi switching, QR scanning and discovery from another device.

### Release versions

Each push to `main` that passes tests and packaging publishes one Pi release for that commit. With `v0.3.0` as the highest release tag, the next release is `v0.3.1`. The release job stamps both package manifests in its build checkout. The versions committed to `main` represent the development baseline.

For a planned minor or major release, run `./bump_version.sh minor` or `./bump_version.sh major` and commit both manifests. A baseline higher than the latest release tag becomes the next release version. The workflow creates the tag after building the wheel and bundle.

To recover a failed release, rerun its failed job in GitHub Actions. The job reuses any release tag on the same commit, uploads the bundle and checksum together to a draft, and publishes once both uploads succeed. A retry of an already published release keeps its assets.

## Configuration

Environment variables are prefixed with `KALFIZ_`.

- `KALFIZ_APP_HOST`
- `KALFIZ_APP_PORT`
- `KALFIZ_MEDIA_ROOT`
- `KALFIZ_RUNTIME_MODE`
- `KALFIZ_DEVICE_HOSTNAME`
- `KALFIZ_KIOSK_URL`
- `KALFIZ_PROVISION_URL`
- `KALFIZ_GRID_DEFAULT_SIZE`
- `KALFIZ_HOTSPOT_SSID`
- `KALFIZ_HOTSPOT_PASSWORD`
- `KALFIZ_HOTSPOT_ADDRESS`
- `KALFIZ_ALLOW_NETWORK_MUTATIONS`
- `KALFIZ_CLIENT_DEV_SERVER_URL`

Example:

```bash
export KALFIZ_MEDIA_ROOT=/var/lib/kalfiz-major-image/media
export KALFIZ_RUNTIME_MODE=runtime
export KALFIZ_DEVICE_HOSTNAME=kalfiz
export KALFIZ_KIOSK_URL=http://127.0.0.1:8000/display
export KALFIZ_CLIENT_DEV_SERVER_URL=http://127.0.0.1:5173
```

`KALFIZ_ALLOW_NETWORK_MUTATIONS` defaults to `false`. Leave it off in local development. On a real Pi, set it to `true` only when you want `/api/provision/wifi` to call `nmcli`.

## Release-driven Raspberry Pi install

Use Raspberry Pi OS Bookworm with the desktop, automatic desktop login, and the WiFi country configured. The Pi needs internet access for the initial installation.

Production installs are designed to come from GitHub Release bundles, not a raw git checkout. GitHub Actions builds the Vue client, stages the assets into the backend package, builds the Python wheel, and publishes a Pi bundle named like `kalfiz-major-image-v0.2.0-pi.tar.gz`.

### Bootstrap install

On a fresh Raspberry Pi:

```bash
sudo apt-get update
sudo apt-get install -y curl
curl -fsSL https://raw.githubusercontent.com/<owner>/<repo>/main/scripts/bootstrap_install_pi.sh -o /tmp/bootstrap_install_pi.sh
sudo bash /tmp/bootstrap_install_pi.sh <owner>/<repo> latest kalfiz
sudo reboot
```

The bootstrap script:

- resolves the requested tag or the latest public release
- downloads the release bundle and checksum
- verifies the checksum
- unpacks the bundle
- runs the bundled Pi installer

### What the bundled installer does

- installs required OS packages:
  - `python3-venv`
  - `chromium`
  - `curl` and `dnsmasq-base`
  - `network-manager`
  - `avahi-daemon`
- creates `/opt/kalfiz-major-image`
- copies deployment scripts, config, and `systemd` units into that install directory
- creates `/var/lib/kalfiz-major-image/media` for uploaded media on the Pi's SD card
- creates `/etc/default/kalfiz-major-image` from [config/kalfiz-major-image.env.sample](/Users/duckworth/projects/kalfizs-major-image/config/kalfiz-major-image.env.sample:1) if needed
- creates a virtualenv and installs the packaged backend wheel
- installs the `systemd` units into `/etc/systemd/system/`
- sets the Pi hostname and enables mDNS
- enables `NetworkManager`, `avahi-daemon`, and `kalfiz-app.service`

After reboot, follow the instructions on the monitor. The desktop launches Chromium using `/etc/xdg/autostart/kalfiz-kiosk.desktop`.

### Environment file on the Pi

The systemd units read environment variables from `/etc/default/kalfiz-major-image`. Use [config/kalfiz-major-image.env.sample](/Users/duckworth/projects/kalfizs-major-image/config/kalfiz-major-image.env.sample:1) as the template.

For Pi installs, the default media path is `/var/lib/kalfiz-major-image/media` so uploaded files live outside the app install directory and can survive uninstalling or replacing the app code.

The installer sets `KALFIZ_RUNTIME_MODE=auto` and generates a random hotspot password on first install or when migrating the old shared default. The root-only environment file retains a custom password. The installer copies the kiosk URL into the desktop launcher, so rerun it after changing that URL.

### Connecting at the table

- **Saved network.** Join the same network on your device. Scan the controller QR code on the monitor or open `http://kalfiz.local:8000/control`. The QR code uses the local IPv4 address. The network must allow devices to reach each other.
- **New venue.** Scan the first code to join `Kalfiz-Setup`. Stay connected if your device warns about internet access. Scan the second code or visit `http://192.168.4.1:8000/provision`. Pick a network or enter its name manually. The list can show cached results while the radio hosts the hotspot. Setup supports open and personal WPA-PSK networks.
- **Handoff.** Tap **Save and connect**. The hotspot pauses while the Pi joins. When the monitor says **Ready to project**, reconnect your device to the same WiFi and scan the controller code or open the address shown. If setup returns, rejoin the hotspot and retry. NetworkManager saves successful profiles in `/etc/NetworkManager/system-connections/`.
- **Standalone.** Choose **Play without WiFi** to keep your device connected directly to the Pi. The controller opens immediately. Reboot to resume automatic network selection.

The Pi generates QR codes locally. The WiFi join code is available only through the loopback display. Network changes require setup mode and `KALFIZ_ALLOW_NETWORK_MUTATIONS=true`. Automatic mode accepts setup requests at the hotspot address. Use a trusted network for play because the controller is available to other devices on the LAN.

### Uninstall from the Pi

Run this on the Pi from a local terminal or over your normal network. Removing the setup hotspot can disconnect an SSH session using it.

```bash
sudo /opt/kalfiz-major-image/scripts/uninstall_pi.sh
```

The script removes the app, Kalfiz services, kiosk autostart entry and setup hotspot. Close the Chromium kiosk window if it is still open. Shared packages, the Pi hostname and saved WiFi networks stay in place.

Uploaded maps and `/etc/default/kalfiz-major-image` survive a reinstall. If you used a custom installation directory, pass the same `INSTALL_DIR` to sudo. Move any media stored inside that directory elsewhere and update `KALFIZ_MEDIA_ROOT` before uninstalling.

If you want to fully clean up later, you can remove the preserved files yourself after checking you no longer need them:

```bash
sudo rm -rf /var/lib/kalfiz-major-image
sudo rm -f /etc/default/kalfiz-major-image
```

If you changed `KALFIZ_MEDIA_ROOT`, check the configured location and back up your maps before deleting any files.

### Boot sequence

The same kiosk page handles setup, controller discovery and map display.

```mermaid
flowchart TD
    A[Power on Pi] --> B{Saved network connected?}
    B -->|Yes| C[Show controller QR code]
    C --> D[Cast map to the monitor]
    B -->|No| E[Start setup hotspot]
    E --> F[Scan join and setup codes]
    F --> G{How will you play?}
    G -->|Standalone| H[Keep hotspot and open controller]
    H --> C
    G -->|Venue WiFi| I[Enter credentials and pause hotspot]
    I --> J{Connected?}
    J -->|Yes| C
    J -->|No| K[Show error and restore hotspot]
    K --> F
```

## Current scope

Implemented now:

- static image support for `jpg`, `jpeg`, `png`, `webp`
- basic media CRUD plus folder creation
- real-time display sync over websocket
- grid overlay controls
- provisioning UI and Pi integration scripts
- Vue frontend split into `/client`
- FastAPI backend split into `/api`

Explicitly deferred:

- gif and mp4 playback
- USB import
- advanced file organization like move/copy
- persisted display state across restarts
- dev containers
