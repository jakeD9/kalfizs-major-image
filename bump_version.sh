#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_PYPROJECT="${ROOT_DIR}/api/pyproject.toml"
CLIENT_PACKAGE_JSON="${ROOT_DIR}/client/package.json"

usage() {
  cat <<'EOF'
Usage:
  ./bump_version.sh patch
  ./bump_version.sh minor
  ./bump_version.sh major
  ./bump_version.sh <x.y.z>

This updates:
  - api/pyproject.toml
  - client/package.json
EOF
}

if [[ $# -ne 1 ]]; then
  usage >&2
  exit 1
fi

TARGET="$1"

python3 - <<'PY' "${TARGET}" "${API_PYPROJECT}" "${CLIENT_PACKAGE_JSON}"
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

target = sys.argv[1]
api_pyproject = Path(sys.argv[2])
client_package_json = Path(sys.argv[3])

api_text = api_pyproject.read_text()
match = re.search(r'^version = "(\d+)\.(\d+)\.(\d+)"$', api_text, re.MULTILINE)
if not match:
    raise SystemExit(f"Could not find version in {api_pyproject}")

major, minor, patch = map(int, match.groups())

if target == "major":
    next_version = f"{major + 1}.0.0"
elif target == "minor":
    next_version = f"{major}.{minor + 1}.0"
elif target == "patch":
    next_version = f"{major}.{minor}.{patch + 1}"
elif re.fullmatch(r"\d+\.\d+\.\d+", target):
    next_version = target
else:
    raise SystemExit("Version must be major, minor, patch, or an explicit x.y.z value")

updated_api = re.sub(
    r'^version = "\d+\.\d+\.\d+"$',
    f'version = "{next_version}"',
    api_text,
    count=1,
    flags=re.MULTILINE,
)
api_pyproject.write_text(updated_api)

package_json = json.loads(client_package_json.read_text())
package_json["version"] = next_version
client_package_json.write_text(json.dumps(package_json, indent=2) + "\n")

print(next_version)
PY

NEW_VERSION="$(python3 - <<'PY' "${API_PYPROJECT}"
from __future__ import annotations

import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text()
match = re.search(r'^version = "(\d+\.\d+\.\d+)"$', text, re.MULTILINE)
if not match:
    raise SystemExit("version lookup failed")
print(match.group(1))
PY
)"

echo "Bumped version to ${NEW_VERSION}"
echo "Next release tag: v${NEW_VERSION}"
