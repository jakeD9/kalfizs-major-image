<script setup lang="ts">
import { faDisplay } from "@fortawesome/free-solid-svg-icons";
import { FontAwesomeIcon } from "@fortawesome/vue-fontawesome";

import { mediaUrl, type GridSettings, type MediaEntry } from "../../lib/api";
import GridOverlay from "../GridOverlay.vue";

defineProps<{ selectedEntry: MediaEntry | null; grid?: GridSettings; busy: boolean }>();
const emit = defineEmits<{ confirm: [] }>();
</script>

<template>
  <section class="preview-workspace" aria-label="Map preview">
    <header class="preview-toolbar">
      <div>
        <span class="kicker">Preview</span>
        <h2 :title="selectedEntry?.name">{{ selectedEntry?.name || "Kalfiz’s Major Image" }}</h2>
      </div>
      <button class="primary-button" :disabled="busy || !selectedEntry" @click="emit('confirm')">
        <FontAwesomeIcon :icon="faDisplay" /> Cast Major Image
      </button>
    </header>
    <div class="map-stage">
      <template v-if="selectedEntry">
        <img :src="mediaUrl(selectedEntry.relative_path)" :alt="selectedEntry.name" />
        <GridOverlay v-if="grid" :grid="grid" />
      </template>
      <div v-else class="empty-preview">
        <img src="./projector.webp" alt="" />
        <h3>Choose a map to preview</h3>
        <p>Select a map from your collection, then cast it to the display.</p>
      </div>
    </div>
  </section>
</template>
