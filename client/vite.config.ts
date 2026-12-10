import { fileURLToPath, URL } from "node:url";

import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [vue()],
  build: {
    manifest: "manifest.json",
    outDir: "dist",
    emptyOutDir: true,
    rollupOptions: {
      input: {
        control: fileURLToPath(new URL("./src/control.ts", import.meta.url)),
        display: fileURLToPath(new URL("./src/display.ts", import.meta.url)),
        provision: fileURLToPath(new URL("./src/provision.ts", import.meta.url)),
      },
    },
  },
  test: {
    environment: "node",
  },
});
