export interface BootConfig {
  page: "control" | "display" | "provision";
  runtimeMode: string;
  controllerUrl: string;
  kioskUrl: string;
  provisionUrl: string;
  hotspotSsid: string;
  hotspotAddress: string;
  deviceHostname: string;
  mdnsHostname: string;
  mediaRoot: string;
}

export function getConfig(): BootConfig {
  return window.__KALFIZ_CONFIG__;
}
