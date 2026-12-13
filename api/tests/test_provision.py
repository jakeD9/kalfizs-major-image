import asyncio
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src import network
from src.app import create_app
from src.config import Settings
from src.models import ProvisionWifiRequest


def test_scan_keeps_strongest_signal_and_handles_colons(monkeypatch):
    monkeypatch.setattr(network, "nmcli", lambda *args: "25:WPA2:A:B\n40::Guest\n90:WPA2:A:B\n99:WPA2:")
    assert network.scan() == [
        {"ssid": "A:B", "secured": True, "signal": 90},
        {"ssid": "Guest", "secured": False, "signal": 40},
    ]


def test_setup_restricted_and_qr_private(tmp_path):
    settings = Settings(media_root=tmp_path, runtime_mode="provision", hotspot_password="test-only")
    app = create_app(settings)
    with TestClient(app) as client:
        assert client.post("/api/provision/wifi", json={"ssid": "New"}).status_code == 409
        assert client.get("/api/provision/qr/wifi").status_code == 403
        assert "test-only" not in client.get("/api/provision/network-status").text
        assert "test-only" not in client.get("/display").text
        assert client.get("/api/provision/qr/setup").content.startswith(b"\x89PNG")
        assert client.post("/api/display-state/apply", json={"active_media_path": "x"}).status_code == 409


def test_standalone_and_setup_lockout(tmp_path):
    settings = Settings(media_root=tmp_path, runtime_mode="provision", allow_network_mutations=True)
    with TestClient(create_app(settings)) as client:
        assert client.get("/").url.path == "/provision"
        assert client.post("/api/provision/standalone", headers={"Origin": "http://other"}).status_code == 403
        assert client.post("/api/provision/standalone").json()["controller_url"] == "http://192.168.4.1:8000/control"
        assert client.get("/").url.path == "/control"
        assert client.post("/api/provision/wifi", json={"ssid": "New"}).status_code == 409


def test_boot_join_failure_retry_and_saved_network(tmp_path, monkeypatch):
    settings = Settings(media_root=tmp_path, runtime_mode="auto", hotspot_password="samplepass",
                        allow_network_mutations=True)
    async def skip_wait(seconds):
        pass

    monkeypatch.setattr(asyncio, "sleep", skip_wait)
    monkeypatch.setattr(network, "SESSION", tmp_path / "standalone")
    monkeypatch.setattr(network, "connection", lambda: ("", ""))
    monkeypatch.setattr(network, "scan", lambda: [])
    monkeypatch.setattr(network, "nmcli", lambda *args: "")
    calls = []

    def activate(ssid, password, hotspot_ip=""):
        calls.append(ssid)
        if password == "incorrect":
            raise subprocess.CalledProcessError(4, "nmcli")
        return hotspot_ip or "192.168.1.42"

    monkeypatch.setattr(network, "activate", activate)
    state = network.Network(settings)
    asyncio.run(state.boot())
    assert state.mode == "provision"
    asyncio.run(state.join(ProvisionWifiRequest(ssid="Tower", password="incorrect")))
    assert state.mode == "provision" and state.message
    asyncio.run(state.join(ProvisionWifiRequest(ssid="Tower", password="new password")))
    assert state.mode == "runtime" and state.address == "192.168.1.42"
    monkeypatch.setattr(network, "connection", lambda: ("Tower", "192.168.1.42"))
    rebooted = network.Network(settings)
    asyncio.run(rebooted.boot())
    assert rebooted.mode == "runtime"
    assert calls == ["Kalfiz-Setup", "Tower", "Kalfiz-Setup", "Tower"]


def test_failed_profile_is_removed_without_exposing_password(tmp_path, monkeypatch):
    monkeypatch.setattr(network, "SAVED_PROFILES", tmp_path)
    commands = []

    def fail_join(*args):
        commands.append(args)
        if "load" in args:
            profile = Path(args[-1])
            assert profile.stat().st_mode & 0o777 == 0o600
            assert "autoconnect=false" in profile.read_text()
        if "up" in args:
            raise subprocess.CalledProcessError(4, "nmcli")

    monkeypatch.setattr(network, "nmcli", fail_join)
    with pytest.raises(subprocess.CalledProcessError):
        network.activate("Test", "private-pass")
    assert "private-pass" not in str(commands)
    assert not list(tmp_path.rglob("*.nmconnection"))


def test_monitor_code_and_concurrent_connection_attempts(tmp_path, monkeypatch):
    settings = Settings(media_root=tmp_path, runtime_mode="provision", allow_network_mutations=True,
                        hotspot_password="test-only")
    app = create_app(settings)

    async def wait_for_shutdown(credentials):
        await asyncio.Event().wait()

    monkeypatch.setattr(app.state.network, "join", wait_for_shutdown)
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        code = client.get("/api/provision/qr/wifi")
        assert code.headers["cache-control"] == "no-store"
        assert code.content.startswith(b"\x89PNG")
        assert client.post("/api/provision/wifi", json={"ssid": "Tower"}).status_code == 202
        assert client.post("/api/provision/wifi", json={"ssid": "Other"}).status_code == 409
        assert client.post("/api/provision/standalone").status_code == 409
        assert client.get("/api/provision/network-status").json()["mode"] == "connecting"


def test_hotspot_profile_is_temporary_and_uses_setup_address(tmp_path, monkeypatch):
    monkeypatch.setattr(network, "RUNTIME_PROFILES", tmp_path)
    monkeypatch.setattr(network, "nmcli", lambda *args: "")
    network.activate("Kalfiz-Setup", "password", "192.168.4.1")
    profile = (tmp_path / "Kalfiz-Setup-AP.nmconnection").read_text()
    assert "mode=ap" in profile
    assert "method=shared" in profile
    assert "address1=192.168.4.1/24" in profile
    assert "autoconnect=false" in profile
