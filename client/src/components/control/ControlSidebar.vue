<script setup lang="ts">
import { faTrash } from "@fortawesome/free-solid-svg-icons";
import { FontAwesomeIcon } from "@fortawesome/vue-fontawesome";

import type { DisplayState, GridSettings } from "../../lib/api";

defineProps<{
  displayState: DisplayState | null;
  selectedLabel: string;
  activePath: string;
  renameInput: string;
  busy: boolean;
}>();

const emit = defineEmits<{
  updateGrid: [partial: Partial<GridSettings>];
  saveGrid: [];
  confirm: [];
  "update:renameInput": [value: string];
  rename: [];
  delete: [];
}>();
</script>

<template>
  <aside class="control-sidebar" aria-label="Display and file controls">
    <section class="sidebar-section">
      <h2>Display State</h2>
      <div class="state-card">
        <span>Selected</span>
        <strong>{{ selectedLabel }}</strong>
      </div>
      <div class="state-card">
        <span>Displayed</span>
        <strong>{{ activePath }}</strong>
      </div>
      <div class="sidebar-actions">
        <button class="primary-button wide-button" type="button" :disabled="busy" @click="emit('confirm')">Cast Image to Display</button>
      </div>
    </section>

    <section class="sidebar-section" v-if="displayState">
      <h2>Grid Alignment</h2>
      <label class="toggle-row">
        <input
          :checked="displayState.grid.enabled"
          type="checkbox"
          @change="emit('updateGrid', { enabled: ($event.target as HTMLInputElement).checked })"
        />
        <span>Grid enabled</span>
      </label>

      <div class="range-field">
        <div>
          <label for="cell-size">Cell Size</label>
          <output>{{ displayState.grid.size }}px</output>
        </div>
        <input
          id="cell-size"
          :value="displayState.grid.size"
          type="range"
          min="8"
          max="512"
          @input="emit('updateGrid', { size: Number(($event.target as HTMLInputElement).value) })"
        />
      </div>

      <div class="range-field">
        <div>
          <label for="offset-x">X Offset</label>
          <output>{{ displayState.grid.offset_x }}px</output>
        </div>
        <input
          id="offset-x"
          :value="displayState.grid.offset_x"
          type="range"
          min="-4096"
          max="4096"
          @input="emit('updateGrid', { offset_x: Number(($event.target as HTMLInputElement).value) })"
        />
      </div>

      <div class="range-field">
        <div>
          <label for="offset-y">Y Offset</label>
          <output>{{ displayState.grid.offset_y }}px</output>
        </div>
        <input
          id="offset-y"
          :value="displayState.grid.offset_y"
          type="range"
          min="-4096"
          max="4096"
          @input="emit('updateGrid', { offset_y: Number(($event.target as HTMLInputElement).value) })"
        />
      </div>

      <button class="secondary-button wide-button" type="button" :disabled="busy" @click="emit('saveGrid')">
        Save Grid Configuration
      </button>
    </section>

    <section class="sidebar-section">
      <h2>Library Tools</h2>
      <label class="control-field">
        <span>Rename selected</span>
        <input
          :value="renameInput"
          type="text"
          placeholder="new-file-name"
          @input="emit('update:renameInput', ($event.target as HTMLInputElement).value)"
        />
      </label>
      <div class="split-actions">
        <button class="secondary-button" type="button" :disabled="busy" @click="emit('rename')">Rename</button>
        <button class="danger-button" type="button" :disabled="busy" @click="emit('delete')">
          <FontAwesomeIcon :icon="faTrash" aria-hidden="true" />
          Delete
        </button>
      </div>
    </section>
  </aside>
</template>
