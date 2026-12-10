from __future__ import annotations

import json
import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from src.app import PACKAGE_ROOT, create_app
from src.config import Settings

PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDAT\x08\x99c\xf8\xcf"
    b"\xc0\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)


def make_client(tmp_path: Path, package_root: Path | None = None) -> TestClient:
    settings = Settings(media_root=tmp_path / "media")
    app = create_app(settings, package_root=package_root)
    return TestClient(app)


def test_health_endpoint(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_status_includes_mdns_urls(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    response = client.get("/api/status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["device_hostname"] == "kalfiz"
    assert payload["mdns_hostname"] == "kalfiz.local"
    assert payload["controller_url"] == "http://kalfiz.local:8000/control"
    assert payload["display_public_url"] == "http://kalfiz.local:8000/display"


def test_shell_routes_include_bootstrap_config(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    response = client.get("/control")
    assert response.status_code == 200
    assert 'window.__KALFIZ_CONFIG__' in response.text
    assert '"page": "control"' in response.text

    display = client.get("/display")
    assert display.status_code == 200
    assert '"page": "display"' in display.text

    provision = client.get("/provision")
    assert provision.status_code == 200
    assert '"page": "provision"' in provision.text


def test_media_crud_flow(tmp_path: Path) -> None:
    client = make_client(tmp_path)

    create_folder = client.post("/api/media/folder", json={"parent_path": "", "folder_name": "maps"})
    assert create_folder.status_code == 201

    upload = client.post(
        "/api/media/upload",
        data={"parent_path": "maps"},
        files={"file": ("battlemap.png", PNG_BYTES, "image/png")},
    )
    assert upload.status_code == 201
    assert upload.json()["entry"]["relative_path"] == "maps/battlemap.png"

    listing = client.get("/api/media", params={"path": "maps"})
    assert listing.status_code == 200
    assert listing.json()["entries"][0]["name"] == "battlemap.png"

    rename = client.patch(
        "/api/media/rename",
        json={"source_path": "maps/battlemap.png", "new_name": "forest"},
    )
    assert rename.status_code == 200
    assert rename.json()["entry"]["relative_path"] == "maps/forest.png"

    delete = client.request("DELETE", "/api/media", json={"target_path": "maps/forest.png"})
    assert delete.status_code == 204


def test_library_root_is_browsable_and_protected(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    marker = tmp_path / "media" / "map.png"
    marker.write_bytes(PNG_BYTES)

    for path in ("", "."):
        rename = client.patch("/api/media/rename", json={"source_path": path, "new_name": "renamed"})
        assert rename.status_code == 400
        delete = client.request("DELETE", "/api/media", json={"target_path": path})
        assert delete.status_code == 400

    assert marker.read_bytes() == PNG_BYTES
    listing = client.get("/api/media")
    assert listing.status_code == 200
    assert [entry["name"] for entry in listing.json()["entries"]] == ["map.png"]


def test_reject_invalid_extensions(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    response = client.post(
        "/api/media/upload",
        data={"parent_path": ""},
        files={"file": ("movie.gif", b"GIF89a", "image/gif")},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file type"


def test_display_state_apply_and_websocket(tmp_path: Path) -> None:
    client = make_client(tmp_path)

    with client.websocket_connect("/ws/display") as websocket:
        initial = websocket.receive_json()
        assert initial["active_media_path"] is None

        apply_response = client.post(
            "/api/display-state/apply",
            json={"active_media_path": "maps/demo.png", "applied": True},
        )
        assert apply_response.status_code == 200

        updated = websocket.receive_json()
        assert updated["active_media_path"] == "maps/demo.png"
        assert updated["applied"] is True


def test_manifest_assets_are_served_in_production_mode(tmp_path: Path) -> None:
    package_root = tmp_path / "package_root"
    (package_root / "static" / "client" / "assets").mkdir(parents=True)
    (package_root / "templates").mkdir(parents=True)
    shutil.copy(PACKAGE_ROOT / "templates" / "shell.html", package_root / "templates" / "shell.html")
    (package_root / "static" / "client" / "manifest.json").write_text(
        json.dumps(
            {
                "src/control.ts": {
                    "file": "assets/control-abc.js",
                    "css": ["assets/control-abc.css"],
                    "isEntry": True,
                }
            }
        )
    )
    (package_root / "static" / "client" / "assets" / "control-abc.js").write_text("console.log('ok');")
    (package_root / "static" / "client" / "assets" / "control-abc.css").write_text("body{color:black;}")

    client = make_client(tmp_path, package_root=package_root)
    response = client.get("/control")
    assert response.status_code == 200
    assert "/assets/control-abc.js" in response.text
    assert "/assets/control-abc.css" in response.text

    asset = client.get("/assets/control-abc.js")
    assert asset.status_code == 200
