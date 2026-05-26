<script setup lang="ts">
import { nextTick, ref } from "vue";

import ControlDialog from "./ControlDialog.vue";

import type { MediaEntry } from "../../lib/api";

defineProps<{
  currentPath: string;
  entries: MediaEntry[];
  selectedEntry: MediaEntry | null;
  busy: boolean;
}>();

const emit = defineEmits<{
  refresh: [];
  pathUp: [];
  select: [entry: MediaEntry];
  deleteEntry: [entry: MediaEntry];
  uploadRequested: [];
  createFolder: [name: string];
}>();

const isFolderPromptOpen = ref(false);
const newFolderName = ref("");
const folderInput = ref<HTMLInputElement | null>(null);

async function openFolderPrompt() {
  newFolderName.value = "";
  isFolderPromptOpen.value = true;
  await nextTick();
  folderInput.value?.focus();
}

function closeFolderPrompt() {
  isFolderPromptOpen.value = false;
}

function submitFolderPrompt() {
  const value = newFolderName.value.trim();
  if (!value) {
    return;
  }
  emit("createFolder", value);
  closeFolderPrompt();
}

function mediaUrl(entry: MediaEntry) {
  return entry.kind === "file" ? `/media/${encodeURI(entry.relative_path)}` : "";
}

function sizeLabel(entry: MediaEntry) {
  if (entry.kind === "folder") {
    return "Folder";
  }
  if (!entry.size) {
    return "File";
  }
  if (entry.size > 1024 * 1024) {
    return `${(entry.size / 1024 / 1024).toFixed(1)} MB`;
  }
  return `${Math.max(1, Math.round(entry.size / 1024))} KB`;
}
</script>

<template>
  <aside class="library-panel" aria-label="Map library">
    <div class="library-action">
      <button class="primary-button wide-button" type="button" :disabled="busy" @click="emit('uploadRequested')">
        <span aria-hidden="true">↥</span>
        Upload New Map
      </button>
    </div>

    <div class="library-path">
      <button class="icon-button" type="button" :disabled="!currentPath || busy" aria-label="Go up one folder" @click="emit('pathUp')">
        ↑
      </button>
      <code>{{ currentPath ? `/${currentPath}` : "/" }}</code>
      <button class="icon-button" type="button" :disabled="busy" aria-label="Refresh library" @click="emit('refresh')">
        ↻
      </button>
    </div>

    <div class="library-scroll">
      <div class="library-heading">
        <p class="section-label">Library</p>
        <div class="library-heading-actions">
          <button
            class="icon-button"
            type="button"
            :disabled="busy"
            aria-label="Create new folder"
            title="Create new folder"
            @click="openFolderPrompt"
          >
            <span class="folder-add-icon" aria-hidden="true">
              <span></span>
            </span>
          </button>
        </div>
      </div>
      <ul class="media-list">
        <li v-if="!entries.length" class="empty-library">
          No files found in this folder yet.
        </li>
        <li v-for="entry in entries" :key="entry.relative_path" class="media-row-item">
          <button
            class="media-row"
            :class="{
              selected: selectedEntry?.relative_path === entry.relative_path,
              folder: entry.kind === 'folder',
            }"
            type="button"
            :disabled="busy"
            @click="emit('select', entry)"
          >
            <span class="media-thumb" aria-hidden="true">
              <img v-if="entry.kind === 'file'" :src="mediaUrl(entry)" alt="" loading="lazy" />
              <span v-else>▰</span>
            </span>
            <span class="media-copy">
              <strong>{{ entry.name }}</strong>
              <small>{{ sizeLabel(entry) }}</small>
            </span>
            <span class="media-affordance" aria-hidden="true">{{ entry.kind === "folder" ? "›" : "•" }}</span>
          </button>
          <button
            class="media-delete-button"
            type="button"
            :disabled="busy"
            :aria-label="`Delete ${entry.name}`"
            :title="`Delete ${entry.name}`"
            @click="emit('deleteEntry', entry)"
          >
            <span class="trash-icon" aria-hidden="true"></span>
          </button>
        </li>
      </ul>
    </div>

    <ControlDialog
      :open="isFolderPromptOpen"
      title="New Folder"
      :description="`Create a folder in ${currentPath ? `/${currentPath}` : 'the root library'}.`"
      title-id="folder-prompt-title"
      @close="closeFolderPrompt"
      @submit="submitFolderPrompt"
    >
      <label class="control-field">
        <span>Folder name</span>
        <input ref="folderInput" v-model="newFolderName" type="text" placeholder="encounter-01" />
      </label>

      <template #footer>
        <button class="ghost-button" type="button" @click="closeFolderPrompt">Cancel</button>
        <button class="primary-button" type="submit" :disabled="busy || !newFolderName.trim()">Create</button>
      </template>
    </ControlDialog>
  </aside>
</template>
