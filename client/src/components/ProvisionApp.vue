<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { provisionWifi, scanNetworks, startStandalone, type WifiNetwork } from "../lib/api";
import { getConfig } from "../lib/config";
import { useNetworkStatus } from "../lib/network";
import WorkshopShell from "./WorkshopShell.vue";

const { status, offline } = useNetworkStatus();
const config = getConfig();
const networks = ref<WifiNetwork[]>([]);
const selected = ref<WifiNetwork>();
const manual = ref(false);
const name = ref("");
const password = ref("");
const showPassword = ref(false);
const scanning = ref(false);
const cached = ref(false);
const submittedAttempt = ref<number>();
const pending = computed(() => submittedAttempt.value !== undefined && status.value?.attempt === submittedAttempt.value);
const error = ref("");
const ssid = computed(() => selected.value?.ssid ?? name.value);
const secure = computed(() => manual.value ? !!password.value : selected.value?.secured);

function signalBars(signal: number) {
  if (signal >= 80) return 4;
  if (signal >= 60) return 3;
  if (signal >= 40) return 2;
  return 1;
}

async function scan() {
  scanning.value = true;
  try {
    const result = await scanNetworks();
    networks.value = result.networks;
    cached.value = result.cached;
  } catch {
    cached.value = true;
  } finally {
    scanning.value = false;
  }
}

watch(() => status.value?.mode, (mode) => {
  if (mode === "provision" && status.value?.enabled) {
    submittedAttempt.value = undefined;
    void scan();
  }
});

function choose(network?: WifiNetwork) {
  selected.value = network;
  manual.value = !network;
  name.value = "";
  password.value = "";
  showPassword.value = false;
  error.value = "";
}

async function connect() {
  submittedAttempt.value = status.value?.attempt;
  error.value = "";
  try {
    await provisionWifi(ssid.value, password.value);
    password.value = "";
  } catch {
    submittedAttempt.value = undefined;
    error.value = "Check the monitor. If setup is still open, reconnect to the hotspot and try again.";
  }
}

async function standalone() {
  try {
    await startStandalone();
    location.assign("/control");
  } catch {
    error.value = "Couldn’t start a session. Check the Pi’s display and try again.";
  }
}
</script>

<template>
  <WorkshopShell class="phone">
    <img class="lantern" src="./control/projector.webp" alt="" />
    <template v-if="pending || offline || status?.mode === 'connecting' || status?.mode === 'recovering'">
      <p class="overline">Network handoff</p>
      <h1>Check the monitor</h1>
      <p>The setup hotspot pauses while the Pi joins WiFi.</p>
      <p>When you see “Ready to project”, join <strong>{{ ssid || "the same network" }}</strong> on your device. Scan the new code or open the controller address on the monitor.</p>
      <a :href="config.controllerUrl">Open {{ config.mdnsHostname }}</a>
      <p>If the Pi can’t connect, rejoin {{ config.hotspotSsid }} and reopen setup to try again.</p>
    </template>
    <h1 v-else-if="!status || status.mode === 'auto'">Opening setup…</h1>
    <template v-else-if="status.mode !== 'provision'">
      <h1>Ready to project</h1>
      <p>Choose a map from your collection and cast it to the table.</p>
      <a class="action" href="/control">Open the controller</a>
    </template>
    <template v-else-if="!status.enabled">
      <h1>WiFi setup is disabled</h1>
      <p>Network changes are turned off for this installation.</p>
    </template>
    <template v-else>
      <p class="overline">Apparatus setup</p>
      <h1>{{ manual || selected ? "Join WiFi" : "Choose a network" }}</h1>
      <p v-if="error || status.message" class="warning" role="alert">{{ error || status.message }}</p>
      <form v-if="manual || selected" @submit.prevent="connect">
        <label v-if="manual">Network name
          <input v-model="name" required maxlength="32" autocapitalize="none" spellcheck="false" />
        </label>
        <h2 v-else>{{ ssid }}</h2>
        <label v-if="manual || secure">Password {{ manual ? "(optional for open WiFi)" : "" }}
          <span class="password">
            <input v-model="password" :type="showPassword ? 'text' : 'password'" :required="!manual"
              minlength="8" maxlength="64" autocomplete="off" autocapitalize="none" spellcheck="false" />
            <button type="button" @click="showPassword = !showPassword">{{ showPassword ? "Hide" : "Show" }}</button>
          </span>
        </label>
        <p>The hotspot will pause. Watch the monitor for the next QR code.</p>
        <button class="action" :disabled="!ssid.trim()">Save and connect</button>
        <button type="button" @click="manual = false; selected = undefined; password = ''">Choose another network</button>
      </form>
      <template v-else>
        <p>Pick the WiFi your device will use during play.</p>
        <div class="networks">
          <button v-for="item in networks" :key="item.ssid" @click="choose(item)">
            <strong>{{ item.ssid }}</strong>
            <small>
              {{ item.secured ? "Secured" : "Open" }}
              <span class="signal-bars" role="img" :aria-label="`WiFi signal: ${signalBars(item.signal)} of 4 bars`">
                <span v-for="bar in 4" :key="bar" :class="{ filled: bar <= signalBars(item.signal) }"
                      :style="{ height: bar * 4 + 'px' }"></span>
              </span>
            </small>
          </button>
        </div>
        <small v-if="cached">The hotspot can limit scanning. Enter a network name if yours is missing.</small>
        <div class="scan-actions">
          <button @click="choose()">Enter manually</button>
          <button :disabled="scanning" @click="scan">{{ scanning ? "Scanning…" : "Scan again" }}</button>
        </div>
        <aside>
          <h2>Playing off the grid?</h2>
          <p>Stay on {{ status.hotspot_ssid }} and play directly from the Pi until the next reboot.</p>
          <button class="action" @click="standalone">Play without WiFi</button>
        </aside>
      </template>
    </template>
  </WorkshopShell>
</template>
