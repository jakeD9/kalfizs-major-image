<script setup lang="ts">
import { faImage } from "@fortawesome/free-solid-svg-icons";
import { FontAwesomeIcon } from "@fortawesome/vue-fontawesome";
import { computed } from "vue";

import type { DisplayState, MediaEntry } from "../../lib/api";

const props = defineProps<{
  selectedEntry: MediaEntry | null;
  previewUrl: string;
  displayState: DisplayState | null;
  message: string;
  isError: boolean;
}>();

const emit = defineEmits<{
  confirm: [];
}>();

const gridColorMap: Record<DisplayState["grid"]["color"], string> = {
  white: "rgba(255, 255, 255, 0.42)",
  black: "rgba(0, 0, 0, 0.5)",
  red: "rgba(255, 180, 171, 0.62)",
  gold: "rgba(255, 183, 125, 0.62)",
  blue: "rgba(125, 194, 255, 0.58)",
  green: "rgba(142, 220, 157, 0.58)",
};

const previewName = computed(() => props.selectedEntry?.name || "Awaiting map selection");
const gridStyle = computed(() => {
  const grid = props.displayState?.grid;
  if (!grid?.enabled) {
    return {};
  }
  const color = gridColorMap[grid.color] ?? gridColorMap.white;
  const thickness = `${grid.thickness}px`;
  return {
    backgroundImage: `linear-gradient(to right, ${color} ${thickness}, transparent ${thickness}), linear-gradient(to bottom, ${color} ${thickness}, transparent ${thickness})`,
    backgroundSize: `${grid.size}px ${grid.size}px`,
    backgroundPosition: `${grid.offset_x}px ${grid.offset_y}px`,
  };
});
</script>

<template>
  <section class="preview-workspace" aria-label="Map preview">
    <div class="preview-toolbar">
      <div class="preview-current">
        <span>Previewing</span>
        <strong>{{ previewName }}</strong>
      </div>
      <div class="preview-actions">
        <button class="primary-button" type="button" @click="emit('confirm')">Cast Image</button>
      </div>
    </div>

    <div class="map-stage">
      <div class="map-frame" :class="{ empty: !previewUrl }">
        <img v-if="previewUrl" :src="previewUrl" :alt="selectedEntry?.name || 'Preview image'" />
        <div v-if="previewUrl && displayState?.grid.enabled" class="stage-grid" :style="gridStyle"></div>
        <div v-if="!previewUrl" class="empty-preview">
          <FontAwesomeIcon :icon="faImage" aria-hidden="true" />
          <h2>Choose a map from the library</h2>
          <p>The selected battlemap appears here with the active grid alignment before it reaches the kiosk display.</p>
        </div>
      </div>
    </div>

    <footer class="preview-message" :class="{ error: isError }">
      <span class="status-dot" aria-hidden="true"></span>
      {{ message }}
    </footer>
  </section>
</template>
