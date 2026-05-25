<script setup lang="ts">
import { ref } from "vue";

import { provisionWifi } from "../lib/api";
import { getConfig } from "../lib/config";

const config = getConfig();
const ssid = ref("");
const password = ref("");
const message = ref("Network changes are disabled by default in local development.");
const isSubmitting = ref(false);

async function submit() {
  isSubmitting.value = true;
  try {
    const payload = await provisionWifi(ssid.value, password.value);
    message.value = payload.message;
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Unable to submit WiFi settings.";
  } finally {
    isSubmitting.value = false;
  }
}
</script>

<template>
  <main class="provision-shell">
    <section class="provision-card">
      <p class="eyebrow">Provisioning Mode</p>
      <h1>Connect this Pi to WiFi</h1>
      <p>Join the hotspot <strong>{{ config.hotspotSsid }}</strong> and open <code>{{ config.hotspotAddress }}</code> if this page is not already open.</p>
      <p>After the Pi joins your WiFi, try <code>{{ config.controllerUrl }}</code> from another device on the same network.</p>
      <div class="stack">
        <label>
          WiFi name
          <input v-model="ssid" type="text" placeholder="Home WiFi" />
        </label>
        <label>
          Password
          <input v-model="password" type="password" placeholder="Optional if network is open" />
        </label>
        <button type="button" :disabled="isSubmitting" @click="submit">
          {{ isSubmitting ? "Connecting..." : "Save and connect" }}
        </button>
      </div>
      <p class="message">{{ message }}</p>
    </section>
  </main>
</template>
