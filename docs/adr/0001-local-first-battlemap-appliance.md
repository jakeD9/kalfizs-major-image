# ADR 0001 · Run the battlemap appliance locally on the Pi

**Decision status** Accepted. **Roadmap status** Phases 1–4 recorded as done in the original roadmap. Phase 5 remains partially done.

## Context

A game master brings a Raspberry Pi and monitor to a tabletop session, joins the venue's WiFi, and controls the battlemap from a phone or laptop. Players place miniatures directly on the screen. The reference setup is a Pi 4 Model B with 4 GB RAM, a 32 GB microSD card and a 32-inch 1440p monitor. The map should retain its proportions, and the grid should align with the physical miniatures. Setup must also work at a venue whose WiFi the Pi has never joined.

## Decision and consequences

- **Deployment.** Run one FastAPI application on Raspberry Pi OS Bookworm. Use native systemd services for startup and recovery, Chromium for the fullscreen kiosk, and NetworkManager for WiFi. Native deployment lets the same OS manage networking and the display. The release process builds the Vue/Vite client and packages its assets with the backend so the Pi can install a release bundle. Developers can run the API and client separately. The early Docker and alternate frontend proposals were exploratory.
- **Media.** Keep JPEG, PNG and WebP images in a configurable directory on local storage. The controller browses the actual directory tree, previews and uploads images, renames and deletes entries, and creates folders. Validate paths, names and supported types at the API boundary. The filesystem is the catalog, so there is no second index to synchronize.
- **Display.** Serve the controller at `/control` and the kiosk at `/display`. Previewing a map must leave the players' screen alone until the game master applies it. One backend process holds the pending and active media references, applied flag and grid settings in memory. The display receives state over `/ws/display`. Grid enablement, cell size and offsets can change during play. Restarting clears the session while preserving the media library.
- **Boot.** On known WiFi, start the app and display kiosk. Without WiFi, start a hotspot and show its name and setup address on the monitor. The user enters credentials at `/provision`, and the OS manages the connection. A successful join should switch the appliance to runtime. A failed join should leave setup reachable for another attempt. Standalone play keeps the hotspot active until reboot. The handoff still needs a physical Pi check.

## Delivery sequence and acceptance

Statuses below carry forward the roadmap. A recorded completion is historical. Pi boot and display behavior still require hardware to verify.

| Phase | Recorded status | Acceptance check |
| --- | --- | --- |
| 1. Core runtime | Done | Start locally and on a connected Pi. Health and status endpoints respond. Manually select a seeded image and see it fullscreen at the kiosk URL. |
| 2. Local media library | Done | From another device, upload and preview a supported image, reject an unsupported extension, create and browse nested folders, then rename and delete entries and check the resulting files on disk. |
| 3. Live display and grid | Done | Preview another image while the current map stays visible. Apply the selection and change grid visibility, size and offsets. Check the monitor updates without a refresh. |
| 4. Pi startup and packaging | Done | Install on a fresh Pi using the deployment instructions. Check media path, port, display URL and kiosk startup configuration. Reboot on known WiFi and verify service ordering, restart recovery and unattended display startup. |
| 5. WiFi fallback | Partially done | Boot without known WiFi, join the hotspot from another device, recover from failed credentials and then join a valid network. Confirm the normal controller and display become available without a manual reboot. |

### Remaining Phase 5 work

The app now selects the network mode through NetworkManager. The desktop launches one Chromium kiosk that follows the setup state through casting. The phone and monitor flows have been exercised with simulated WiFi. Complete these checks on a Pi before closing the phase.

- [ ] On a Pi, verify hotspot readiness and service ordering on a cold boot with no known WiFi. Ensure the monitor shows usable connection instructions when the setup page is reachable.
- [ ] Submit invalid credentials and verify that the monitor and setup page explain the failure and allow another attempt.
- [ ] After a successful join, ensure the appliance leaves provisioning mode, the hotspot is down, the app uses runtime settings and the display kiosk opens. Reboot on the saved network and confirm normal startup.

- [ ] Choose standalone mode and cast a map while connected directly to the Pi. Reboot and confirm automatic selection resumes.

See [boot mode selection](../../api/src/network.py), [service units](../../systemd), [provisioning endpoint](../../api/src/provision.py) and the [deployment guide](../../README.md).

## Deferred scope and earlier ideas

GIF and MP4 playback, USB import, move/copy and advanced reorganization, persisted display sessions, and a dev container remain deferred. The original product sketch also considered image sizing or zoom tools. The roadmap listed a Finder-like library, repository organization and revisiting the media path as unprioritized improvements. The installer now uses a configurable media directory outside the application installation.

The old roadmap also listed the separate Vue client and release-built assets as deferred. The [client](../../client), [asset staging script](../../scripts/stage_client_assets.sh) and [release workflow](../../.github/workflows/release.yml) now implement that structure.

## Source history

This record consolidates the product sketch in `docs/plan.md`, the scoped delivery plan in `docs/implementation.md` and the status ledger in `docs/roadmap.md`. Their pre-migration contents are available at Git revision `99ba534`. The implementation plan establishes the v1 scope where the product sketch considered several options.
