#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
context=$(mktemp -d)
trap 'rm -rf "$context"' EXIT
(cd client && yarn build)
./scripts/stage_client_assets.sh
uv build --wheel api --out-dir "$context/api/dist"
cp -R scripts config systemd "$context/"
COPYFILE_DISABLE=1 "$context/scripts/build_release_bundle.sh" local
cp tests/pi/{Dockerfile,nmcli,systemctl,hostnamectl,walkthrough.py,lifecycle.sh} "$context/"
docker build --platform linux/arm64 -t kalfiz-pi-test "$context"
for scenario in retry standalone saved; do
  docker run --platform linux/arm64 --rm --network none --shm-size=512m \
    -e SCENARIO="$scenario" kalfiz-pi-test
done
