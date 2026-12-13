<script setup lang="ts">
import { onMounted, ref } from "vue";

import ControlHeader from "./control/ControlHeader.vue";
import GridCalibration from "./control/GridCalibration.vue";
import ControlStatusBar from "./control/ControlStatusBar.vue";
import MediaLibrary from "./control/MediaLibrary.vue";
import PreviewWorkspace from "./control/PreviewWorkspace.vue";
import UploadRitualModal from "./control/UploadRitualModal.vue";
import "./control/control.css";

import {
  applyDisplay,
  createFolder,
  deleteMedia,
  getDisplayState,
  listMedia,
  renameMedia,
  type GridSettings,
  type MediaEntry,
  updateDisplayState,
  uploadMedia,
} from "../lib/api";
import { getConfig } from "../lib/config";

const config = getConfig();
const currentPath = ref("");
const selectedEntry = ref<MediaEntry | null>(null);
const activePath = ref<string | null>(null);
const grid = ref<GridSettings>();
const message = ref("Ready.");
const isError = ref(false);
const entries = ref<MediaEntry[]>([]);
const uploadFile = ref<File | null>(null);
const isUploadOpen = ref(false);
const isBusy = ref(false);

function setMessage(text: string, error = false) {
  message.value = text;
  isError.value = error;
}

async function perform(action: () => Promise<void>) {
  isBusy.value = true;
  try {
    await action();
  } catch (error) {
    setMessage(error instanceof Error ? error.message : "Something went wrong.", true);
  } finally {
    isBusy.value = false;
  }
}

async function loadEntries() {
  entries.value = await listMedia(currentPath.value);
}

async function loadDisplay() {
  const state = await getDisplayState();
  activePath.value = state.active_media_path;
  grid.value = state.grid;
}

async function init() {
  await Promise.all([loadEntries(), loadDisplay()]);
}

function selectEntry(entry: MediaEntry) {
  if (entry.kind === "folder") {
    openFolder(entry.relative_path);
    return;
  }
  selectedEntry.value = entry;
  setMessage(`Previewing ${entry.name}.`);
}

function openFolder(path: string) {
  currentPath.value = path;
  selectedEntry.value = null;
  void perform(loadEntries);
}

function pathUp() {
  if (!currentPath.value) {
    return;
  }
  openFolder(currentPath.value.split("/").slice(0, -1).join("/"));
}

async function confirmSelection() {
  const entry = selectedEntry.value;
  if (!entry) {
    setMessage("Select an image before applying it to the display.", true);
    return;
  }
  await perform(async () => {
    const state = await applyDisplay(entry.relative_path);
    activePath.value = state.active_media_path;
    setMessage(`Projecting ${entry.name}.`);
  });
}

async function submitUpload() {
  const file = uploadFile.value;
  if (!file) {
    setMessage("Choose an image to upload first.", true);
    return;
  }
  await perform(async () => {
    const uploaded = await uploadMedia(currentPath.value, file);
    setMessage(`Uploaded ${uploaded.name}.`);
    uploadFile.value = null;
    isUploadOpen.value = false;
    await loadEntries();
  });
}

async function submitFolder(folderName: string) {
  const value = folderName.trim();
  if (!value) {
    setMessage("Enter a folder name first.", true);
    return;
  }
  await perform(async () => {
    await createFolder(currentPath.value, value);
    setMessage(`Created folder ${value}.`);
    await loadEntries();
  });
}

async function renameEntry(entry: MediaEntry, newName: string) {
  const value = newName.trim();
  if (!value) {
    setMessage("Enter the new name first.", true);
    return;
  }
  await perform(async () => {
    await renameMedia(entry.relative_path, value);
    if (selectedEntry.value?.relative_path === entry.relative_path) {
      selectedEntry.value = null;
    }
    setMessage(`Renamed item to ${value}.`);
    await loadEntries();
  });
}

async function deleteEntry(entry: MediaEntry) {
  const confirmMessage = entry.kind === "folder"
    ? `Delete folder ${entry.name} and everything inside it?`
    : `Delete ${entry.name}?`;
  if (!window.confirm(confirmMessage)) {
    return;
  }
  await perform(async () => {
    await deleteMedia(entry.relative_path);
    setMessage(`Deleted ${entry.name}.`);
    if (selectedEntry.value?.relative_path === entry.relative_path) {
      selectedEntry.value = null;
    }
    await loadEntries();
  });
}

async function saveGrid(grid: GridSettings) {
  await perform(async () => {
    const state = await updateDisplayState({ grid });
    activePath.value = state.active_media_path;
    setMessage("Grid calibration applied.");
  });
}

onMounted(() => {
  perform(init);
});
</script>

<template>
  <main class="control-console">
    <ControlHeader :active-path="activePath" />

    <div class="control-layout">
      <MediaLibrary
        :current-path="currentPath"
        :entries="entries"
        :active-path="activePath"
        :selected-entry="selectedEntry"
        :busy="isBusy"
        @refresh="perform(loadEntries)"
        @path-up="pathUp"
        @select="selectEntry"
        @delete-entry="deleteEntry"
        @rename-entry="renameEntry"
        @upload-requested="isUploadOpen = true"
        @create-folder="submitFolder"
      />

      <PreviewWorkspace
        :selected-entry="selectedEntry"
        :grid="grid"
        :busy="isBusy"
        @confirm="confirmSelection"
      />

      <GridCalibration
        v-if="grid"
        v-model="grid"
        :busy="isBusy"
        @apply="saveGrid"
      />
    </div>

    <ControlStatusBar :config="config" :message="message" :is-error="isError" />

    <UploadRitualModal
      :open="isUploadOpen"
      :current-path="currentPath"
      v-model:file="uploadFile"
      :busy="isBusy"
      @close="isUploadOpen = false"
      @submit="submitUpload"
    />
  </main>
</template>
