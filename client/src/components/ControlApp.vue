<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import {
  applyDisplay,
  createFolder,
  deleteMedia,
  getDisplayState,
  listMedia,
  renameMedia,
  type DisplayState,
  type MediaEntry,
  updateDisplayState,
  uploadMedia,
} from "../lib/api";
import { getConfig } from "../lib/config";

const config = getConfig();
const currentPath = ref("");
const selectedEntry = ref<MediaEntry | null>(null);
const displayState = ref<DisplayState | null>(null);
const message = ref("Ready.");
const isError = ref(false);
const entries = ref<MediaEntry[]>([]);
const uploadFile = ref<File | null>(null);
const folderName = ref("");
const renameInput = ref("");

const previewUrl = computed(() =>
  selectedEntry.value?.kind === "file" ? `/media/${encodeURI(selectedEntry.value.relative_path)}` : "",
);
const pendingPath = computed(() => selectedEntry.value?.relative_path || displayState.value?.pending_media_path || "None");
const activePath = computed(() => displayState.value?.active_media_path || "None");

function setMessage(text: string, error = false) {
  message.value = text;
  isError.value = error;
}

async function loadEntries() {
  entries.value = await listMedia(currentPath.value);
}

async function loadDisplay() {
  displayState.value = await getDisplayState();
}

async function init() {
  await Promise.all([loadEntries(), loadDisplay()]);
}

function selectEntry(entry: MediaEntry) {
  if (entry.kind === "folder") {
    currentPath.value = entry.relative_path;
    void loadEntries();
    return;
  }
  selectedEntry.value = entry;
}

function pathUp() {
  if (!currentPath.value) {
    return;
  }
  currentPath.value = currentPath.value.split("/").slice(0, -1).join("/");
  void loadEntries();
}

function onUploadChange(event: Event) {
  const input = event.target as HTMLInputElement;
  uploadFile.value = input.files?.[0] || null;
}

async function queueSelection() {
  if (!selectedEntry.value) {
    setMessage("Select an image before queueing it.", true);
    return;
  }
  displayState.value = await updateDisplayState({
    pending_media_path: selectedEntry.value.relative_path,
    applied: false,
  });
  setMessage(`Queued ${selectedEntry.value.name}. Confirm it when you are ready.`);
}

async function confirmSelection() {
  if (!selectedEntry.value) {
    setMessage("Select an image before applying it to the display.", true);
    return;
  }
  displayState.value = await applyDisplay(selectedEntry.value.relative_path);
  setMessage(`Applied ${selectedEntry.value.name} to the display.`);
}

async function submitUpload() {
  if (!uploadFile.value) {
    setMessage("Choose an image to upload first.", true);
    return;
  }
  await uploadMedia(currentPath.value, uploadFile.value);
  setMessage(`Uploaded ${uploadFile.value.name}.`);
  uploadFile.value = null;
  await loadEntries();
}

async function submitFolder() {
  const value = folderName.value.trim();
  if (!value) {
    setMessage("Enter a folder name first.", true);
    return;
  }
  await createFolder(currentPath.value, value);
  folderName.value = "";
  setMessage(`Created folder ${value}.`);
  await loadEntries();
}

async function submitRename() {
  if (!selectedEntry.value) {
    setMessage("Select a file or folder before renaming it.", true);
    return;
  }
  const value = renameInput.value.trim();
  if (!value) {
    setMessage("Enter the new name first.", true);
    return;
  }
  await renameMedia(selectedEntry.value.relative_path, value);
  renameInput.value = "";
  selectedEntry.value = null;
  setMessage(`Renamed item to ${value}.`);
  await loadEntries();
}

async function submitDelete() {
  if (!selectedEntry.value) {
    setMessage("Select a file or folder before deleting it.", true);
    return;
  }
  if (!window.confirm(`Delete ${selectedEntry.value.name}?`)) {
    return;
  }
  await deleteMedia(selectedEntry.value.relative_path);
  setMessage(`Deleted ${selectedEntry.value.name}.`);
  selectedEntry.value = null;
  await loadEntries();
}

async function saveGrid() {
  if (!displayState.value) {
    return;
  }
  displayState.value = await updateDisplayState({
    grid: displayState.value.grid,
  });
  setMessage("Updated grid settings.");
}

onMounted(() => {
  init().catch((error: Error) => setMessage(error.message, true));
});
</script>

<template>
  <main class="shell">
    <section class="hero">
      <div>
        <p class="eyebrow">Controller</p>
        <h1>Kalfiz Major Image</h1>
        <p class="lede">Manage battlemap images on disk and push a confirmed selection to the fullscreen kiosk display.</p>
      </div>
      <div class="status-card">
        <p>Mode: <strong>{{ config.runtimeMode }}</strong></p>
        <p>Media root: <code>{{ config.mediaRoot }}</code></p>
        <p>Controller URL: <code>{{ config.controllerUrl }}</code></p>
        <p>Hostname: <code>{{ config.mdnsHostname }}</code></p>
        <p>Kiosk URL: <code>{{ config.kioskUrl }}</code></p>
      </div>
    </section>

    <section class="panel-grid">
      <section class="panel">
        <div class="panel-header">
          <h2>Library</h2>
          <button type="button" class="secondary" @click="loadEntries">Refresh</button>
        </div>
        <div class="path-row">
          <button type="button" class="secondary" @click="pathUp">Up</button>
          <code>{{ currentPath ? `/${currentPath}` : "/" }}</code>
        </div>
        <ul class="media-list">
          <li v-if="!entries.length" class="media-item">
            <span>No files found in this folder yet.</span>
          </li>
          <li
            v-for="entry in entries"
            :key="entry.relative_path"
            class="media-item"
            :class="{ selected: selectedEntry?.relative_path === entry.relative_path }"
          >
            <div>
              <strong>{{ entry.name }}</strong>
              <div class="message">{{ entry.kind === "folder" ? "Folder" : `${Math.round((entry.size || 0) / 1024)} KB` }}</div>
            </div>
            <button type="button" class="secondary" @click="selectEntry(entry)">
              {{ entry.kind === "folder" ? "Open" : "Select" }}
            </button>
          </li>
        </ul>
      </section>

      <section class="panel">
        <div class="panel-header">
          <h2>File Actions</h2>
        </div>
        <div class="stack">
          <label>
            Upload image
            <input type="file" accept=".jpg,.jpeg,.png,.webp" @change="onUploadChange" />
          </label>
          <button type="button" @click="submitUpload">Upload</button>
          <label>
            New folder
            <input v-model="folderName" type="text" placeholder="encounter-01" />
          </label>
          <button type="button" @click="submitFolder">Create folder</button>
          <label>
            Rename selected
            <input v-model="renameInput" type="text" placeholder="new-file-name" />
          </label>
          <button type="button" @click="submitRename">Rename</button>
          <button type="button" class="danger" @click="submitDelete">Delete selected</button>
        </div>
      </section>

      <section class="panel">
        <div class="panel-header">
          <h2>Display State</h2>
        </div>
        <div class="preview-card">
          <p>Selected file</p>
          <strong>{{ pendingPath }}</strong>
        </div>
        <div class="preview-card">
          <p>Active file</p>
          <strong>{{ activePath }}</strong>
        </div>
        <div class="stack">
          <button type="button" class="secondary" @click="queueSelection">Queue selection</button>
          <button type="button" @click="confirmSelection">Confirm on display</button>
        </div>
        <div v-if="displayState" class="stack">
          <label>
            <input v-model="displayState.grid.enabled" type="checkbox" />
            Grid enabled
          </label>
          <label>
            Cell size
            <input v-model.number="displayState.grid.size" type="number" min="8" max="512" />
          </label>
          <label>
            Offset X
            <input v-model.number="displayState.grid.offset_x" type="number" min="-4096" max="4096" />
          </label>
          <label>
            Offset Y
            <input v-model.number="displayState.grid.offset_y" type="number" min="-4096" max="4096" />
          </label>
          <button type="button" class="secondary" @click="saveGrid">Save grid</button>
        </div>
      </section>
    </section>

    <section class="panel">
      <div class="panel-header">
        <h2>Preview</h2>
        <span class="message" :style="{ color: isError ? '#fca5a5' : undefined }">{{ message }}</span>
      </div>
      <div class="preview-surface">
        <img v-if="previewUrl" :src="previewUrl" :alt="selectedEntry?.name || 'Preview image'" />
        <p v-else>Select an image to preview it here before pushing to the kiosk display.</p>
      </div>
    </section>
  </main>
</template>
