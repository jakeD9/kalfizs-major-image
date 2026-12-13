import asyncio
from io import BytesIO
from typing import Literal

import segno
from fastapi import APIRouter, HTTPException, Request, Response
from segno.helpers import make_wifi_data

from . import network
from .models import ProvisionWifiRequest
from .network import NETWORK_ERRORS, Network


def provision_routes(state: Network) -> APIRouter:
    router = APIRouter(prefix="/api/provision")
    settings = state.settings

    def require_setup(request: Request):
        if not settings.allow_network_mutations or state.mode != "provision":
            raise HTTPException(409, "WiFi setup is closed. Check the monitor for the next step.")
        if settings.runtime_mode == "auto" and (
            request.scope["server"][0] != state.hotspot_ip or request.url.hostname != state.hotspot_ip
        ):
            raise HTTPException(403, "Join the setup hotspot first.")
        if request.headers.get("origin") not in (None, f"http://{request.headers.get('host')}"):
            raise HTTPException(403, "Open setup from the address on the monitor.")

    def controller_url():
        if state.address and state.mode in ("standalone", "runtime"):
            return f"http://{state.address}:{settings.app_port}/control"
        return settings.controller_url

    @router.get("/network-status")
    async def status(response: Response):
        response.headers["Cache-Control"] = "no-store"
        return {
            "mode": state.mode,
            "attempt": state.attempt,
            "message": state.message,
            "ssid": state.ssid,
            "address": state.address,
            "controller_url": controller_url(),
            "hotspot_ssid": settings.hotspot_ssid,
            "hotspot_address": state.setup_url,
            "enabled": settings.allow_network_mutations,
        }

    @router.get("/networks")
    async def networks(request: Request):
        require_setup(request)
        try:
            found = await asyncio.to_thread(network.scan)
        except NETWORK_ERRORS:
            found = []
        require_setup(request)
        visible = [item for item in found if item["ssid"] != settings.hotspot_ssid]
        if visible:
            state.networks = visible
        return {"networks": state.networks, "cached": not visible}

    @router.post("/wifi", status_code=202)
    async def join(request: Request, credentials: ProvisionWifiRequest):
        require_setup(request)
        state.attempt += 1
        state.mode = "connecting"
        state.message = ""
        state.task = asyncio.create_task(state.join(credentials))
        return {"message": "Joining WiFi. Follow the monitor to reconnect."}

    @router.post("/standalone")
    async def standalone(request: Request):
        require_setup(request)
        if settings.runtime_mode == "auto":
            network.SESSION.touch()
        state.mode = "standalone"
        state.address = state.hotspot_ip
        state.ssid = settings.hotspot_ssid
        state.message = ""
        return {"controller_url": controller_url()}

    @router.get("/qr/{purpose}")
    async def qr(request: Request, purpose: Literal["wifi", "setup", "control"]):
        if purpose == "wifi":
            if not request.client or request.client.host not in ("127.0.0.1", "::1"):
                raise HTTPException(403, "Available only on the Pi monitor.")
            if state.mode not in ("provision", "standalone") or not settings.hotspot_password:
                raise HTTPException(404)
            data = make_wifi_data(ssid=settings.hotspot_ssid, password=settings.hotspot_password, security="WPA")
        elif purpose == "setup":
            data = state.setup_url
        else:
            data = controller_url()
        image = BytesIO()
        segno.make_qr(data, error="m").save(image, kind="png", scale=10)
        return Response(image.getvalue(), media_type="image/png", headers={"Cache-Control": "no-store"})

    return router
