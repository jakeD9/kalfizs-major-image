<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import ControlHeader from "./control/ControlHeader.vue";
import ControlSidebar from "./control/ControlSidebar.vue";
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
  type DisplayState,
  type GridSettings,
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
const renameInput = ref("");
const isUploadOpen = ref(false);
const isBusy = ref(false);

const previewUrl = computed(() =>
  selectedEntry.value?.kind === "file" ? `/media/${encodeURI(selectedEntry.value.relative_path)}` : "",
);
const activePath = computed(() => displayState.value?.active_media_path || "None");
const selectedLabel = computed(() => selectedEntry.value?.name || "No map selected");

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
  displayState.value = await getDisplayState();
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
  renameInput.value = entry.name;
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
  currentPath.value = currentPath.value.split("/").slice(0, -1).join("/");
  selectedEntry.value = null;
  void perform(loadEntries);
}

function setUploadFile(file: File | null) {
  uploadFile.value = file;
}

async function confirmSelection() {
  if (!selectedEntry.value) {
    setMessage("Select an image before applying it to the display.", true);
    return;
  }
  await perform(async () => {
    displayState.value = await applyDisplay(selectedEntry.value?.relative_path || "");
    setMessage(`Applied ${selectedEntry.value?.name} to the display.`);
  });
}

async function submitUpload() {
  if (!uploadFile.value) {
    setMessage("Choose an image to upload first.", true);
    return;
  }
  await perform(async () => {
    const uploaded = await uploadMedia(currentPath.value, uploadFile.value as File);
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
  await perform(async () => {
    await renameMedia(selectedEntry.value?.relative_path || "", value);
    renameInput.value = "";
    selectedEntry.value = null;
    setMessage(`Renamed item to ${value}.`);
    await loadEntries();
  });
}

async function submitDelete() {
  if (!selectedEntry.value) {
    setMessage("Select a file or folder before deleting it.", true);
    return;
  }
  await deleteEntry(selectedEntry.value);
}

async function deleteEntry(entry: MediaEntry) {
  let confirmMessage = `Delete ${entry.name}?`;
  if (entry.kind === "folder") {
    let childCount = 0;
    try {
      childCount = (await listMedia(entry.relative_path)).length;
    } catch {
      childCount = 0;
    }
    confirmMessage = childCount
      ? `Delete folder ${entry.name}? This will also remove ${childCount} item${childCount === 1 ? "" : "s"} inside it.`
      : `Delete folder ${entry.name}?`;
  }
  if (!window.confirm(confirmMessage)) {
    return;
  }
  await perform(async () => {
    const deletedName = entry.name;
    await deleteMedia(entry.relative_path);
    setMessage(`Deleted ${deletedName}.`);
    if (selectedEntry.value?.relative_path === entry.relative_path) {
      selectedEntry.value = null;
    }
    await loadEntries();
  });
}

function updateGrid(partial: Partial<GridSettings>) {
  if (!displayState.value) {
    return;
  }
  displayState.value = {
    ...displayState.value,
    grid: {
      ...displayState.value.grid,
      ...partial,
    },
  };
}

async function saveGrid() {
  if (!displayState.value) {
    return;
  }
  await perform(async () => {
    displayState.value = await updateDisplayState({
      grid: displayState.value?.grid,
    });
    setMessage("Updated grid settings.");
  });
}

onMounted(() => {
  perform(init);
});
</script>

<template>
  <main class="control-console">
    <ControlHeader :config="config" />

    <div class="control-layout">
      <MediaLibrary
        :current-path="currentPath"
        :entries="entries"
        :selected-entry="selectedEntry"
        :busy="isBusy"
        @refresh="perform(loadEntries)"
        @path-up="pathUp"
        @select="selectEntry"
        @delete-entry="deleteEntry"
        @upload-requested="isUploadOpen = true"
        @create-folder="submitFolder"
      />

      <PreviewWorkspace
        :selected-entry="selectedEntry"
        :preview-url="previewUrl"
        :display-state="displayState"
        :message="message"
        :is-error="isError"
        @confirm="confirmSelection"
      />

      <ControlSidebar
        :display-state="displayState"
        :selected-label="selectedLabel"
        :active-path="activePath"
        :rename-input="renameInput"
        :busy="isBusy"
        @update-grid="updateGrid"
        @save-grid="saveGrid"
        @confirm="confirmSelection"
        @update:rename-input="renameInput = $event"
        @rename="submitRename"
        @delete="submitDelete"
      />
    </div>

    <ControlStatusBar :config="config" :message="message" :is-error="isError" />

    <UploadRitualModal
      :open="isUploadOpen"
      :current-path="currentPath"
      :file="uploadFile"
      :busy="isBusy"
      @close="isUploadOpen = false"
      @update:file="setUploadFile"
      @submit="submitUpload"
    />
  </main>
</template>
