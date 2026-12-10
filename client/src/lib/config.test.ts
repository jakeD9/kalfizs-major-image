import { describe, expect, it } from "vitest";

import type { BootConfig } from "./config";

describe("boot config contract", () => {
  it("matches the control page shape expected by the client", () => {
    const config: BootConfig = {
      page: "control",
      runtimeMode: "runtime",
      controllerUrl: "http://kalfiz.local:8000/control",
      kioskUrl: "http://127.0.0.1:8000/display",
      provisionUrl: "http://127.0.0.1:8000/provision",
      hotspotSsid: "Kalfiz-Setup",
      hotspotAddress: "http://192.168.4.1:8000/provision",
      deviceHostname: "kalfiz",
      mdnsHostname: "kalfiz.local",
      mediaRoot: "/var/lib/kalfiz-major-image/media",
    };

    expect(config.page).toBe("control");
    expect(config.controllerUrl).toContain("/control");
  });
});
