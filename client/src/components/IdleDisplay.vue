<script setup lang="ts">
import { getConfig } from "../lib/config";
import { useNetworkStatus } from "../lib/network";
import WorkshopShell from "./WorkshopShell.vue";

const { status, offline } = useNetworkStatus();
const config = getConfig();
const localScreen = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
</script>

<template>
  <WorkshopShell class="monitor">
    <h1 v-if="offline || !status || status.mode === 'auto'">Waking the apparatus…</h1>
    <template v-else-if="status.mode === 'connecting' || status.mode === 'recovering'">
      <img class="lantern" src="./control/projector.webp" alt="" />
      <h1>{{ status.mode === "connecting" ? "Joining WiFi…" : "Restoring the setup hotspot…" }}</h1>
      <p v-if="status.message" class="warning">{{ status.message }}</p>
      <p v-else>Your device may disconnect. Keep this screen in view for the next step.</p>
    </template>
    <template v-else-if="status.mode === 'provision' || status.mode === 'standalone'">
      <p class="overline">{{ status.mode === "standalone" ? "Standalone session" : "First steps" }}</p>
      <h1>{{ status.mode === "standalone" ? "Ready to project" : "Connect your spellbook" }}</h1>
      <p v-if="status.message" class="warning">{{ status.message }}</p>
      <div class="steps">
        <article>
          <h2>1 · Join {{ status.hotspot_ssid }}</h2>
          <img v-if="localScreen && status.enabled" class="qr" :src="'/api/provision/qr/wifi'" alt="Join the Pi hotspot" />
          <p>Scan to join on your device. Stay connected even without internet.</p>
        </article>
        <article v-if="status.mode === 'provision'">
          <h2>2 · Open setup</h2>
          <img class="qr" :src="'/api/provision/qr/setup'" alt="Open WiFi setup" />
          <p>{{ status.hotspot_address }}</p>
        </article>
        <article v-else>
          <h2>2 · Open the controller</h2>
          <img class="qr" :src="'/api/provision/qr/control'" alt="Open map controller" />
          <p>{{ status.controller_url }}</p>
        </article>
      </div>
    </template>
    <template v-else>
      <img class="lantern" src="./control/projector.webp" alt="" />
      <p class="overline">Kalfiz’s Major Image</p>
      <h1>Ready to project</h1>
      <p>Join <strong>{{ status.ssid || "the Pi’s network" }}</strong> on your device. Scan the code or open the controller address below.</p>
      <img class="qr" :key="status.controller_url" :src="'/api/provision/qr/control'" alt="Open the map controller" />
      <h2>{{ config.controllerUrl }}</h2>
      <p v-if="status.address">{{ status.controller_url }}</p>
    </template>
  </WorkshopShell>
</template>
