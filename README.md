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
- Raspberry Pi helper scripts and `systemd` units for:
  - app startup
  - Chromium kiosk launch
  - boot mode selection
  - provisioning hotspot startup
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

Target OS: Raspberry Pi OS Bookworm.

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
  - `chromium-browser`
  - `network-manager`
  - `avahi-daemon`
- creates `/opt/kalfiz-major-image`
- copies deployment scripts, config, and `systemd` units into that install directory
- creates `/var/lib/kalfiz-major-image/media` for uploaded media on the Pi's SD card
- creates `/etc/default/kalfiz-major-image` from [config/kalfiz-major-image.env.sample](/Users/duckworth/projects/kalfizs-major-image/config/kalfiz-major-image.env.sample:1) if needed
- creates a virtualenv and installs the packaged backend wheel
- installs the `systemd` units into `/etc/systemd/system/`
- sets the Pi hostname and enables mDNS
- enables `NetworkManager`, `avahi-daemon`, and `kalfiz-boot.service`

After reboot, the controller UI should be reachable at `http://kalfiz.local:8000/control` by default.

### Environment file on the Pi

The systemd units read environment variables from `/etc/default/kalfiz-major-image`. Use [config/kalfiz-major-image.env.sample](/Users/duckworth/projects/kalfizs-major-image/config/kalfiz-major-image.env.sample:1) as the template.

For Pi installs, the default media path is `/var/lib/kalfiz-major-image/media` so uploaded files live outside the app install directory and can survive uninstalling or replacing the app code.

Important note:

- You generally only need to enable `kalfiz-boot.service`
- `kalfiz-boot.service` decides whether to start runtime mode or provisioning mode
- The app, kiosk, and hotspot services are started by that boot service as needed

### Uninstall from the Pi

To remove the app and `systemd` units while preserving uploaded media and the environment file:

```bash
sudo /opt/kalfiz-major-image/scripts/uninstall_pi.sh
```

That script:

- stops and disables the Kalfiz services
- removes the Kalfiz unit files from `/etc/systemd/system/`
- removes `/opt/kalfiz-major-image`
- leaves `/var/lib/kalfiz-major-image/media` or your configured `KALFIZ_MEDIA_ROOT` in place
- leaves `/etc/default/kalfiz-major-image` in place

If you want to fully clean up later, you can remove the preserved files yourself after checking you no longer need them:

```bash
sudo rm -rf /var/lib/kalfiz-major-image
sudo rm -f /etc/default/kalfiz-major-image
```

If you changed `KALFIZ_MEDIA_ROOT`, remove that directory instead of `/var/lib/kalfiz-major-image`.

### Boot sequence

This is the startup flow after the Pi reboots and `kalfiz-boot.service` runs.

```mermaid
sequenceDiagram
    participant S as systemd
    participant B as kalfiz-boot.service
    participant M as boot mode check
    participant A as kalfiz-app.service
    participant K as kalfiz-kiosk.service
    participant H as provision hotspot service
    participant P as provision kiosk service

    S->>B: Start at boot
    B->>M: Check NetworkManager connection state

    alt Already connected to WiFi
        M->>B: runtime mode
        B->>A: Start app backend
        B->>K: Start display kiosk
        B->>H: Stop provisioning hotspot
        B->>P: Stop provisioning kiosk
    else Not connected
        M->>B: provision mode
        B->>H: Start WiFi hotspot
        B->>A: Start app backend
        B->>P: Start provisioning kiosk
    end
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
