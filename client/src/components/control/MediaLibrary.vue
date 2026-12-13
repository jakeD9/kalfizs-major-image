<script setup lang="ts">
import {
  faArrowUp, faEllipsis, faFolder, faFolderPlus, faRotateRight, faUpload,
} from "@fortawesome/free-solid-svg-icons";
import { FontAwesomeIcon } from "@fortawesome/vue-fontawesome";
import { ref } from "vue";

import { mediaUrl, type MediaEntry } from "../../lib/api";
import ControlDialog from "./ControlDialog.vue";

defineProps<{
  currentPath: string;
  entries: MediaEntry[];
  selectedEntry: MediaEntry | null;
  activePath?: string | null;
  busy: boolean;
}>();

const emit = defineEmits<{
  refresh: [];
  pathUp: [];
  select: [entry: MediaEntry];
  deleteEntry: [entry: MediaEntry];
  renameEntry: [entry: MediaEntry, name: string];
  uploadRequested: [];
  createFolder: [name: string];
}>();

const promptOpen = ref(false);
const target = ref<MediaEntry | null>(null);
const name = ref("");

function openPrompt(entry: MediaEntry | null) {
  target.value = entry;
  name.value = entry?.name ?? "";
  promptOpen.value = true;
}

function submitName() {
  const value = name.value.trim();
  if (!value) return;
  if (target.value) emit("renameEntry", target.value, value);
  else emit("createFolder", value);
  promptOpen.value = false;
}

function sizeLabel(entry: MediaEntry) {
  if (entry.kind === "folder") return "Folder";
  if (!entry.size) return "File";
  if (entry.size > 1024 * 1024) return `${(entry.size / 1024 / 1024).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(entry.size / 1024))} KB`;
}
</script>

<template>
  <aside class="library-panel" aria-label="Map Collection">
    <div class="library-actions">
      <button class="primary-button" :disabled="busy" @click="emit('uploadRequested')">
        <FontAwesomeIcon :icon="faUpload" /> Upload
      </button>
      <button aria-label="New folder" title="New folder" :disabled="busy" @click="openPrompt(null)">
        <FontAwesomeIcon :icon="faFolderPlus" />
      </button>
      <button aria-label="Refresh collection" title="Refresh collection" :disabled="busy" @click="emit('refresh')">
        <FontAwesomeIcon :icon="faRotateRight" />
      </button>
    </div>
    <div class="library-path">
      <button v-if="currentPath" aria-label="Up one folder" :disabled="busy" @click="emit('pathUp')">
        <FontAwesomeIcon :icon="faArrowUp" />
      </button>
      <FontAwesomeIcon v-else :icon="faFolder" />
      <strong :title="currentPath">{{ currentPath || "Map Collection" }}</strong>
    </div>
    <ul class="collection">
      <li v-if="!entries.length && !busy" class="empty-library">Upload a map or create a folder to get started.</li>
      <li v-for="entry in entries" :key="entry.relative_path" :class="{ selected: selectedEntry?.relative_path === entry.relative_path }">
        <button class="media-row" :disabled="busy" :title="entry.name" @click="emit('select', entry)">
          <img v-if="entry.kind === 'file'" :src="mediaUrl(entry.relative_path)" alt="" loading="lazy" />
          <FontAwesomeIcon v-else :icon="faFolder" />
          <span>
            <strong>{{ entry.name }}</strong>
            <small v-if="entry.relative_path === activePath"><span class="live-dot"></span> Projecting</small>
            <small v-else>{{ sizeLabel(entry) }}</small>
          </span>
        </button>
        <button :disabled="busy" :aria-label="`Manage ${entry.name}`" @click="openPrompt(entry)">
          <FontAwesomeIcon :icon="faEllipsis" />
        </button>
      </li>
    </ul>
    <img v-if="selectedEntry" class="projector" src="./projector.webp" alt="" />
    <ControlDialog
      :open="promptOpen"
      :title="target ? 'Manage ' + target.name : 'New folder'"
      @close="promptOpen = false"
      @submit="submitName"
    >
      <label>
        {{ target ? "New name" : "Folder name" }}
        <input v-model="name" autofocus required @focus="($event.target as HTMLInputElement).select()" />
      </label>
      <template #footer>
        <button
          v-if="target"
          class="delete-button"
          type="button"
          :disabled="busy"
          @click="promptOpen = false; emit('deleteEntry', target)"
        >Delete</button>
        <button type="button" @click="promptOpen = false">Cancel</button>
        <button class="primary-button" :disabled="busy || !name.trim() || name.trim() === target?.name">
          {{ target ? "Rename" : "Create" }}
        </button>
      </template>
    </ControlDialog>
  </aside>
</template>
