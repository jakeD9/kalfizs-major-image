from __future__ import annotations

import asyncio
import json
import mimetypes
import subprocess
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, File, Form, Request, Response, UploadFile, WebSocket, WebSocketDisconnect, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import Settings, get_settings
from .display_state import DisplayStateStore
from .media import MediaLibrary
from .models import (
    ApplyDisplaySelection,
    CreateFolderRequest,
    DeleteMediaRequest,
    DisplayState,
    DisplayStateUpdate,
    ProvisionResult,
    ProvisionWifiRequest,
    RenameMediaRequest,
)

PACKAGE_ROOT = Path(__file__).resolve().parent
TEMPLATES_DIR = PACKAGE_ROOT / "templates"
CLIENT_STATIC_DIR = PACKAGE_ROOT / "static" / "client"
CLIENT_ASSETS_DIR = CLIENT_STATIC_DIR / "assets"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

DEV_ENTRYPOINTS = {
    "control": "src/control.ts",
    "display": "src/display.ts",
    "provision": "src/provision.ts",
}

PAGE_TITLES = {
    "control": "Kalfiz Major Image Controller",
    "display": "Kalfiz Major Image Display",
    "provision": "Kalfiz Major Image Provisioning",
}


class FrontendAssets:
    def __init__(self, client_static_dir: Path, client_dev_server_url: str | None = None) -> None:
        self.client_static_dir = client_static_dir
        self.client_dev_server_url = client_dev_server_url.rstrip("/") if client_dev_server_url else None
        self._manifest_cache: dict[str, Any] | None = None

    def context_for_page(self, page: str) -> dict[str, Any]:
        if self.client_dev_server_url:
            return {
                "dev_server_url": self.client_dev_server_url,
                "dev_entry": DEV_ENTRYPOINTS[page],
                "module_entry": None,
                "stylesheets": [],
            }

        entry = self._manifest_entry(page)
        if entry is None:
            return {
                "dev_server_url": None,
                "dev_entry": None,
                "module_entry": None,
                "stylesheets": [],
            }

        manifest = self._read_manifest()
        visited: set[str] = set()
        stylesheets: list[str] = []

        def collect_styles(chunk: dict[str, Any]) -> None:
            for key in chunk.get("imports", []):
                if key not in visited:
                    visited.add(key)
                    collect_styles(manifest[key])
            for path in chunk.get("css", []):
                url = self._asset_url(path)
                if url not in stylesheets:
                    stylesheets.append(url)

        collect_styles(entry)
        return {
            "dev_server_url": None,
            "dev_entry": None,
            "module_entry": self._asset_url(entry["file"]),
            "stylesheets": stylesheets,
        }

    def _manifest_entry(self, page: str) -> dict[str, Any] | None:
        manifest = self._read_manifest()
        if not manifest:
            return None

        preferred_keys = (
            f"src/{page}.ts",
            f"{page}.html",
            page,
        )
        for key in preferred_keys:
            if key in manifest:
                return manifest[key]

        for key, entry in manifest.items():
            if not isinstance(entry, dict):
                continue
            if not entry.get("isEntry"):
                continue
            file_name = str(entry.get("file", ""))
            if page in key or page in file_name:
                return entry
        return None

    def _read_manifest(self) -> dict[str, Any]:
        if self._manifest_cache is not None:
            return self._manifest_cache

        manifest_path = self.client_static_dir / "manifest.json"
        if not manifest_path.exists():
            self._manifest_cache = {}
            return self._manifest_cache

        self._manifest_cache = json.loads(manifest_path.read_text())
        return self._manifest_cache

    def _asset_url(self, value: str) -> str:
        normalized = value.removeprefix("./").removeprefix("/")
        normalized = normalized.removeprefix("assets/")
        return f"/assets/{normalized}"


def create_app(settings: Settings | None = None, package_root: Path | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    resolved_root = package_root or PACKAGE_ROOT
    media_library = MediaLibrary(app_settings.media_root)
    state_store = DisplayStateStore(
        DisplayState(
            grid={"size": app_settings.grid_default_size},
        )
    )
    frontend_assets = FrontendAssets(
        client_static_dir=resolved_root / "static" / "client",
        client_dev_server_url=app_settings.client_dev_server_url,
    )

    app = FastAPI(title=app_settings.app_title)
    if (resolved_root / "static" / "client" / "assets").exists():
        app.mount("/assets", StaticFiles(directory=str(resolved_root / "static" / "client" / "assets")), name="assets")
    app.state.settings = app_settings
    app.state.media_library = media_library
    app.state.display_state = state_store
    app.state.frontend_assets = frontend_assets

    @app.get("/", response_class=HTMLResponse)
    async def root() -> Response:
        if app_settings.runtime_mode == "provision":
            return RedirectResponse(url="/provision", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
        return RedirectResponse(url="/control", status_code=status.HTTP_307_TEMPORARY_REDIRECT)

    @app.get("/control", response_class=HTMLResponse)
    async def control_page(request: Request) -> HTMLResponse:
        return _render_page(request, "control")

    @app.get("/display", response_class=HTMLResponse)
    async def display_page(request: Request) -> HTMLResponse:
        return _render_page(request, "display")

    @app.get("/provision", response_class=HTMLResponse)
    async def provision_page(request: Request) -> HTMLResponse:
        return _render_page(request, "provision")

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/status")
    async def status_summary() -> dict[str, object]:
        return {
            "runtime_mode": app_settings.runtime_mode,
            "media_root": str(app_settings.media_root),
            "display_state": state_store.snapshot().model_dump(mode="json"),
            "kiosk_url": app_settings.kiosk_url,
            "device_hostname": app_settings.device_hostname,
            "mdns_hostname": app_settings.mdns_hostname,
            "controller_url": app_settings.controller_url,
            "display_public_url": app_settings.display_public_url,
            "provision_url": app_settings.provision_url,
            "client_dev_server_url": app_settings.client_dev_server_url,
        }

    @app.get("/api/media")
    async def list_media(path: str = "") -> dict[str, object]:
        return {"entries": [entry.model_dump(mode="json") for entry in media_library.list_entries(path)]}

    @app.post("/api/media/upload", status_code=status.HTTP_201_CREATED)
    async def upload_media(
        parent_path: str = Form(default=""),
        file: UploadFile = File(...),
    ) -> dict[str, object]:
        entry = media_library.save_upload(parent_path, file)
        return {"entry": entry.model_dump(mode="json")}

    @app.post("/api/media/folder", status_code=status.HTTP_201_CREATED)
    async def create_folder(request_data: CreateFolderRequest) -> dict[str, object]:
        entry = media_library.create_folder(request_data.parent_path, request_data.folder_name)
        return {"entry": entry.model_dump(mode="json")}

    @app.patch("/api/media/rename")
    async def rename_media(request_data: RenameMediaRequest) -> dict[str, object]:
        entry = media_library.rename(request_data.source_path, request_data.new_name)
        return {"entry": entry.model_dump(mode="json")}

    @app.delete("/api/media")
    async def delete_media(request_data: DeleteMediaRequest) -> Response:
        media_library.delete(request_data.target_path)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/api/display-state")
    async def get_display_state() -> dict[str, object]:
        return state_store.snapshot().model_dump(mode="json")

    @app.put("/api/display-state")
    async def update_display_state(request_data: DisplayStateUpdate) -> dict[str, object]:
        state = await state_store.update(request_data)
        return state.model_dump(mode="json")

    @app.post("/api/display-state/apply")
    async def apply_display(request_data: ApplyDisplaySelection) -> dict[str, object]:
        state = await state_store.apply_selection(request_data.active_media_path)
        return state.model_dump(mode="json")

    @app.websocket("/ws/display")
    async def display_state_socket(websocket: WebSocket) -> None:
        await state_store.register(websocket)
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            state_store.unregister(websocket)

    @app.get("/media/{relative_path:path}")
    async def serve_media(relative_path: str) -> FileResponse:
        file_path = media_library.file_path_for_serving(relative_path)
        return FileResponse(file_path, media_type=mimetypes.guess_type(file_path.name)[0])

    @app.post("/api/provision/wifi")
    async def provision_wifi(request_data: ProvisionWifiRequest) -> dict[str, object]:
        result = await _run_wifi_provision(app_settings, request_data)
        return result.model_dump(mode="json")

    @app.get("/api/provision/network-status")
    async def network_status() -> dict[str, str]:
        return {
            "mode": app_settings.runtime_mode,
            "hotspot_ssid": app_settings.hotspot_ssid,
            "hotspot_address": app_settings.hotspot_address,
        }

    return app


def _render_page(request: Request, page: str) -> HTMLResponse:
    settings: Settings = request.app.state.settings
    frontend_assets: FrontendAssets = request.app.state.frontend_assets
    bootstrap = {
        "page": page,
        "runtimeMode": settings.runtime_mode,
        "controllerUrl": settings.controller_url,
        "kioskUrl": settings.kiosk_url,
        "provisionUrl": settings.provision_url,
        "hotspotSsid": settings.hotspot_ssid,
        "hotspotAddress": settings.hotspot_address,
        "deviceHostname": settings.device_hostname,
        "mdnsHostname": settings.mdns_hostname,
        "mediaRoot": str(settings.media_root),
    }
    return templates.TemplateResponse(
        request=request,
        name="shell.html",
        context={
            "request": request,
            "page": page,
            "page_title": PAGE_TITLES[page],
            "bootstrap_json": json.dumps(bootstrap),
            **frontend_assets.context_for_page(page),
        },
    )


async def _run_wifi_provision(settings: Settings, request_data: ProvisionWifiRequest) -> ProvisionResult:
    if not settings.allow_network_mutations:
        return ProvisionResult(
            success=False,
            message="Network mutations are disabled. Set KALFIZ_ALLOW_NETWORK_MUTATIONS=true on the Pi to enable WiFi provisioning.",
        )

    command = ["nmcli", "device", "wifi", "connect", request_data.ssid]
    if request_data.password:
        command.extend(["password", request_data.password])

    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    if process.returncode == 0:
        return ProvisionResult(success=True, message=stdout.decode().strip() or "Connected successfully")
    return ProvisionResult(success=False, message=stderr.decode().strip() or "Failed to connect")


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "src.app:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=False,
    )


app = create_app()
