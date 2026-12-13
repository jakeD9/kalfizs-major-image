"""Drive the installed wheel from separate kiosk and controller browser contexts."""
import os
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8000"
SCENARIO = os.environ["SCENARIO"]


def setup(display, device):
    display.goto(BASE + "/display")
    if SCENARIO == "saved":
        display.get_by_text("Ready to project").wait_for()
        display.get_by_text("Old Tower").wait_for()
        return

    display.get_by_text("2 · Open setup").wait_for()
    expect(display.locator(".qr")).to_have_count(2)
    for code in display.locator(".qr").all():
        code.evaluate("img => img.decode()")
    device.goto(BASE + "/provision")
    device.get_by_text("Old Tower", exact=True).wait_for()
    expect(device.locator(".networks")).not_to_contain_text("%")
    assert [row.locator(".filled").count() for row in device.locator(".signal-bars").all()] == [4, 3, 2]

    if SCENARIO == "standalone":
        device.get_by_text("Play without WiFi").click()
        device.wait_for_url(BASE + "/control")
        display.get_by_text("Standalone session").wait_for()
        assert Path("/run/kalfiz-major-image/standalone").exists()
        return

    device.get_by_text("Old Tower", exact=True).click()
    device.locator("input").fill("wrong password")
    device.get_by_text("Save and connect").click()
    display.get_by_text("Couldn’t connect").wait_for()
    device.get_by_role("alert").wait_for()
    assert not list(Path("/etc/NetworkManager/system-connections").glob("*.nmconnection"))
    device.locator("input").fill("open sesame")
    device.get_by_text("Save and connect").click()
    display.get_by_text("Ready to project").wait_for()
    display.get_by_text("on your device").wait_for()
    assert device.request.get(BASE + "/api/provision/networks").status == 409


def cast(display, device):
    device.goto(BASE + "/control")
    device.get_by_role("button", name="Upload", exact=True).click()
    device.locator("input[type=file]").set_input_files({
        "name": "tower.png", "mimeType": "image/png", "buffer": device.screenshot()
    })
    device.get_by_role("dialog").get_by_role("button", name="Upload").click()
    device.get_by_title("tower.png", exact=True).click()
    device.get_by_text("Cast Major Image").click()
    image = display.get_by_alt_text("Battlemap display")
    expect(image).to_be_visible()
    image.evaluate("img => img.decode()")
    assert "tower.png" in image.get_attribute("src")
    device.get_by_role("switch").check()
    device.get_by_label("Cell size").fill("64")
    device.get_by_text("Apply grid").click()
    expect(display.locator(".grid-overlay")).to_have_css("background-size", "64px 64px, 64px 64px")


for _ in range(100):
    try:
        with urlopen(BASE + "/api/provision/network-status", timeout=1):
            break
    except OSError:
        time.sleep(0.1)
else:
    raise RuntimeError("App did not start")

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path="/usr/bin/chromium")
    display = browser.new_page(viewport={"width": 1280, "height": 720})
    device = browser.new_page(viewport={"width": 1024, "height": 768})
    setup(display, device)
    cast(display, device)
    browser.close()
    print(f"PASS {SCENARIO} — setup, upload, cast and grid")
