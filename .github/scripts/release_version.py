"""Print the release version for the checked-out commit (Python 3.11+)."""

import json
import re
import subprocess
import tomllib
from pathlib import Path


def versions(*args: str) -> list[tuple[int, ...]]:
    tags = subprocess.check_output(["git", "tag", "--list", *args], text=True)
    return [
        tuple(map(int, tag[1:].split(".")))
        for tag in tags.splitlines()
        if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag)
    ]


def release_version() -> tuple[int, ...]:
    api = tomllib.loads(Path("api/pyproject.toml").read_text())["project"]["version"]
    client = json.loads(Path("client/package.json").read_text())["version"]
    if api != client or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", api):
        raise SystemExit(f"Expected matching x.y.z versions, got API {api} and client {client}")

    existing = versions("--points-at", "HEAD")
    if existing:
        return max(existing)

    baseline = tuple(map(int, api.split(".")))
    latest = max(versions(), default=None)
    if latest is None or baseline > latest:
        return baseline
    major, minor, patch = latest
    return major, minor, patch + 1


if __name__ == "__main__":
    print(".".join(map(str, release_version())))
