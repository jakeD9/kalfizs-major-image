"""Verify the installed wheel resolves each page's production assets."""

from src.app import FrontendAssets, PACKAGE_ROOT

client_dir = PACKAGE_ROOT / "static" / "client"
assets = FrontendAssets(client_dir, client_dev_server_url=None)

for page in ("control", "display", "provision"):
    context = assets.context_for_page(page)
    if not context["module_entry"] or not context["stylesheets"]:
        raise SystemExit(f"Missing packaged script or stylesheet for {page}")
    for url in [context["module_entry"], *context["stylesheets"]]:
        if not (client_dir / url.lstrip("/")).is_file():
            raise SystemExit(f"Missing packaged asset for {page}: {url}")
