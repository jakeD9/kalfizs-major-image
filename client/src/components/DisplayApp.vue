<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";

import { getDisplayState, type DisplayState } from "../lib/api";

const displayState = ref<DisplayState | null>(null);
const reconnectTimer = ref<number | null>(null);
let socket: WebSocket | null = null;

const isVisible = computed(() => Boolean(displayState.value?.active_media_path && displayState.value?.applied));
const imageUrl = computed(() => {
  if (!displayState.value?.active_media_path || !displayState.value.applied) {
    return "";
  }
  const stamp = encodeURIComponent(displayState.value.updated_at || Date.now().toString());
  return `/media/${encodeURI(displayState.value.active_media_path)}?t=${stamp}`;
});
const gridColorMap: Record<DisplayState["grid"]["color"], string> = {
  white: "rgba(255, 255, 255, 0.32)",
  black: "rgba(0, 0, 0, 0.46)",
  red: "rgba(255, 180, 171, 0.52)",
  gold: "rgba(255, 183, 125, 0.52)",
  blue: "rgba(125, 194, 255, 0.48)",
  green: "rgba(142, 220, 157, 0.48)",
};
const gridStyle = computed(() => {
  const grid = displayState.value?.grid;
  if (!grid) {
    return {};
  }
  const color = gridColorMap[grid.color] ?? gridColorMap.white;
  const thickness = `${grid.thickness}px`;
  return {
    backgroundImage: `linear-gradient(${color} ${thickness}, transparent ${thickness}), linear-gradient(90deg, ${color} ${thickness}, transparent ${thickness})`,
    backgroundSize: `${grid.size}px ${grid.size}px`,
    backgroundPosition: `${grid.offset_x}px ${grid.offset_y}px`,
  };
});

async function connect() {
  displayState.value = await getDisplayState();
  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  socket = new WebSocket(`${protocol}://${window.location.host}/ws/display`);
  socket.addEventListener("message", (event) => {
    displayState.value = JSON.parse(event.data) as DisplayState;
  });
  socket.addEventListener("close", () => {
    reconnectTimer.value = window.setTimeout(() => {
      void connect();
    }, 1000);
  });
}

onMounted(() => {
  void connect();
});

onUnmounted(() => {
  socket?.close();
  if (reconnectTimer.value) {
    window.clearTimeout(reconnectTimer.value);
  }
});
</script>

<template>
  <main class="display-shell">
    <div v-if="isVisible && displayState?.grid.enabled" class="grid-overlay" :style="gridStyle"></div>
    <img v-if="isVisible" class="display-image" :src="imageUrl" alt="Battlemap display" />
    <div v-else class="display-empty">
      <div>
        <p>Kalfiz Major Image</p>
        <h1>No image is active yet</h1>
        <p>Use the controller UI on the local network to choose and confirm a battlemap.</p>
      </div>
    </div>
  </main>
</template>
