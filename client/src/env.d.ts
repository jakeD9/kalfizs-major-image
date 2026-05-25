declare global {
  interface Window {
    __KALFIZ_CONFIG__: import("./lib/config").BootConfig;
  }
}

export {};
