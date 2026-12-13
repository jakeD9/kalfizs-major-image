<script setup lang="ts">
import GridOverlay from "./GridOverlay.vue";
import { computed, onMounted, onUnmounted, ref } from "vue";

import { mediaUrl, type DisplayState } from "../lib/api";

const displayState = ref<DisplayState | null>(null);
let reconnectTimer: number | undefined;
let socket: WebSocket | null = null;

const isVisible = computed(() => Boolean(displayState.value?.active_media_path && displayState.value?.applied));
const imageUrl = computed(() => {
  if (!displayState.value?.active_media_path || !displayState.value.applied) {
    return "";
  }
  const stamp = encodeURIComponent(displayState.value.updated_at || Date.now().toString());
  return `${mediaUrl(displayState.value.active_media_path)}?t=${stamp}`;
});

function connect() {
  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  socket = new WebSocket(`${protocol}://${window.location.host}/ws/display`);
  socket.addEventListener("message", (event) => {
    displayState.value = JSON.parse(event.data) as DisplayState;
  });
  socket.onclose = () => {
    reconnectTimer = window.setTimeout(connect, 1000);
  };
}

onMounted(connect);

onUnmounted(() => {
  window.clearTimeout(reconnectTimer);
  if (socket) {
    socket.onclose = null;
    socket.close();
  }
});
</script>

<template>
  <main class="display-shell">
    <GridOverlay v-if="isVisible && displayState" :grid="displayState.grid" />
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
