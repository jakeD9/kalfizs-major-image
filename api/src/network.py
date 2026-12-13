"""NetworkManager operations for the Pi's single WiFi radio."""

import asyncio
import os
import subprocess
from contextlib import suppress
from ipaddress import IPv4Address
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from .config import Settings
from .models import ProvisionWifiRequest

HOTSPOT = "Kalfiz-Setup-AP"
SESSION = Path("/run/kalfiz-major-image/standalone")
RUNTIME_PROFILES = Path("/run/NetworkManager/system-connections")
SAVED_PROFILES = Path("/etc/NetworkManager/system-connections")
NETWORK_ERRORS = (OSError, subprocess.SubprocessError, ValueError)


def nmcli(*args: str) -> str:
    return subprocess.run(
        ["nmcli", "--wait", "30", *args], check=True, capture_output=True,
        text=True, timeout=35, env={**os.environ, "LC_ALL": "C.UTF-8"},
    ).stdout.rstrip("\n")


def scan() -> list[dict]:
    rows = nmcli("-t", "-e", "no", "-f", "SIGNAL,SECURITY,SSID",
                 "device", "wifi", "list", "ifname", "wlan0", "--rescan", "yes")
    networks = {}
    for row in rows.splitlines():
        signal, security, ssid = row.split(":", 2)
        if ssid and int(signal) > networks.get(ssid, {}).get("signal", -1):
            networks[ssid] = {"ssid": ssid, "signal": int(signal), "secured": security not in ("", "--")}
    return sorted(networks.values(), key=lambda item: -item["signal"])


def connection() -> tuple[str, str]:
    for interface in ("wlan0", "eth0"):
        try:
            values = nmcli("-e", "no", "-g", "GENERAL.CONNECTION,IP4.ADDRESS",
                           "device", "show", interface).splitlines()
            if len(values) < 2 or values[0] in ("", "--", HOTSPOT):
                continue
            address = str(IPv4Address(values[1].split("/")[0]))
            if interface == "eth0":
                return "Ethernet", address
            ssid = nmcli("-e", "no", "-g", "802-11-wireless.ssid", "connection", "show", "id", values[0])
            return ssid, address
        except NETWORK_ERRORS:
            continue
    return "", ""


def keyfile_value(value: str) -> str:
    return value.replace("\\", "\\\\").replace(" ", "\\s")


def activate(ssid: str, password: str | None, hotspot_ip: str = "") -> str:
    # Root-only keyfiles keep credentials out of command arguments and logs.
    directory = RUNTIME_PROFILES if hotspot_ip else SAVED_PROFILES
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    name = HOTSPOT if hotspot_ip else f"Kalfiz-{uuid4()}"
    path = directory / f"{name}.nmconnection"
    profile = (
        f"[connection]\nid={name}\ntype=wifi\ninterface-name=wlan0\nautoconnect=false\n"
        f"[wifi]\nssid={keyfile_value(ssid)}\n"
    )
    if hotspot_ip:
        profile += f"mode=ap\n[ipv4]\nmethod=shared\naddress1={hotspot_ip}/24\n"
    else:
        profile += "mode=infrastructure\nhidden=true\n[ipv4]\nmethod=auto\n"
    if password:
        profile += f"[wifi-security]\nkey-mgmt=wpa-psk\npsk={keyfile_value(password)}\n"
    with os.fdopen(os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600), "w") as file:
        file.write(profile)
    try:
        nmcli("connection", "load", str(path))
        nmcli("connection", "up", "id", name)
        if hotspot_ip:
            return hotspot_ip
        connected, address = connection()
        if not address or connected != ssid:
            raise ValueError("WiFi did not acquire an address")
        nmcli("connection", "modify", "id", name, "connection.autoconnect", "yes")
        return address
    except NETWORK_ERRORS:
        with suppress(*NETWORK_ERRORS):
            nmcli("connection", "delete", "id", name)
        path.unlink(missing_ok=True)
        raise


class Network:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.mode = settings.runtime_mode
        self.ssid = ""
        self.address = ""
        self.attempt = 0
        self.message = ""
        self.networks: list[dict] = []
        self.task: asyncio.Task | None = None
        self.hotspot_ip = str(IPv4Address(urlsplit(settings.hotspot_address).hostname))

    @property
    def setup_url(self) -> str:
        return f"http://{self.hotspot_ip}:{self.settings.app_port}/provision"

    async def boot(self):
        if SESSION.exists() and self.settings.allow_network_mutations:
            await self.restore_hotspot()
            if self.mode == "provision":
                self.mode = "standalone"
            return
        self.ssid, self.address = await asyncio.to_thread(connection)
        if self.address or not self.settings.allow_network_mutations:
            self.mode = "runtime"
            return
        with suppress(*NETWORK_ERRORS):
            self.networks = await asyncio.to_thread(scan)
        # A saved connection can finish associating during the scan.
        for _ in range(5):
            self.ssid, self.address = await asyncio.to_thread(connection)
            if self.address:
                self.mode = "runtime"
                return
            await asyncio.sleep(1)
        await self.restore_hotspot()

    async def restore_hotspot(self, message: str = ""):
        self.mode = "recovering"
        password = self.settings.hotspot_password
        if not password:
            self.message = "The setup password is missing. Run the Pi installer again."
            return
        while True:
            try:
                await asyncio.to_thread(activate, self.settings.hotspot_ssid, password, self.hotspot_ip)
                break
            except NETWORK_ERRORS:
                self.message = "Hotspot unavailable. Check WiFi on the Pi. Retrying…"
                await asyncio.sleep(5)
        self.message = message
        self.mode = "provision"
        self.address = self.hotspot_ip
        self.ssid = self.settings.hotspot_ssid

    async def join(self, request: ProvisionWifiRequest):
        # Give the phone time to receive the response before its connection drops.
        await asyncio.sleep(1)
        try:
            await asyncio.to_thread(nmcli, "connection", "down", "id", HOTSPOT)
            self.address = await asyncio.to_thread(activate, request.ssid, request.password)
            self.ssid = request.ssid
            self.mode = "runtime"
            self.message = ""
        except NETWORK_ERRORS:
            await self.restore_hotspot(
                "Couldn’t connect. Rejoin the setup hotspot and check the network name and password."
            )
