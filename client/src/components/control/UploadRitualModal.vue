<script setup lang="ts">
import { faUpload } from "@fortawesome/free-solid-svg-icons";
import { FontAwesomeIcon } from "@fortawesome/vue-fontawesome";

import ControlDialog from "./ControlDialog.vue";

const props = defineProps<{
  open: boolean;
  currentPath: string;
  file: File | null;
  busy: boolean;
}>();

const emit = defineEmits<{
  close: [];
  "update:file": [file: File | null];
  submit: [];
}>();

function onUploadChange(event: Event) {
  const input = event.target as HTMLInputElement;
  emit("update:file", input.files?.[0] || null);
}

function onDrop(event: DragEvent) {
  emit("update:file", event.dataTransfer?.files?.[0] || null);
}
</script>

<template>
  <ControlDialog
    :open="open"
    size="md"
    title="New Image Ritual"
    :description="`Bind a new realm to ${props.currentPath ? `/${props.currentPath}` : 'the collection'}.`"
    title-id="upload-title"
    @close="emit('close')"
    @submit="emit('submit')"
  >
    <label class="drop-zone" @drop.prevent="onDrop" @dragover.prevent>
      <input type="file" accept=".jpg,.jpeg,.png,.webp" @change="onUploadChange" />
      <FontAwesomeIcon :icon="faUpload" aria-hidden="true" />
      <strong>{{ file?.name || "Choose or drop a battlemap" }}</strong>
      <small>JPG, PNG, or WEBP</small>
    </label>

    <template #footer>
      <button class="ghost-button" type="button" :disabled="busy" @click="emit('close')">Cancel</button>
      <button class="primary-button" type="submit" :disabled="busy || !file">Begin Upload</button>
    </template>
  </ControlDialog>
</template>
