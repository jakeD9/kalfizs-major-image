<script setup lang="ts">
import type { DisplayState, GridSettings } from "../../lib/api";

const gridColorOptions: Array<{ value: GridSettings["color"]; label: string }> = [
  { value: "white", label: "White" },
  { value: "black", label: "Black" },
  { value: "red", label: "Dragon Red" },
  { value: "gold", label: "Ancient Gold" },
  { value: "blue", label: "Arcane Blue" },
  { value: "green", label: "Verdant Green" },
];

defineProps<{
  displayState: DisplayState | null;
  selectedLabel: string;
  activePath: string;
  busy: boolean;
}>();

const emit = defineEmits<{
  updateGrid: [partial: Partial<GridSettings>];
  saveGrid: [];
  confirm: [];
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
      <h2>Grid Settings</h2>
      <label class="toggle-row">
        <input
          :checked="displayState.grid.enabled"
          type="checkbox"
          @change="emit('updateGrid', { enabled: ($event.target as HTMLInputElement).checked })"
        />
        <span>Grid enabled</span>
      </label>

      <label class="control-field">
        <span>Grid color</span>
        <select
          :value="displayState.grid.color"
          @change="emit('updateGrid', { color: ($event.target as HTMLSelectElement).value as GridSettings['color'] })"
        >
          <option v-for="option in gridColorOptions" :key="option.value" :value="option.value">
            {{ option.label }}
          </option>
        </select>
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
          <label for="grid-thickness">Line Thickness</label>
          <output>{{ displayState.grid.thickness }}px</output>
        </div>
        <input
          id="grid-thickness"
          :value="displayState.grid.thickness"
          type="range"
          min="1"
          max="8"
          @input="emit('updateGrid', { thickness: Number(($event.target as HTMLInputElement).value) })"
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
  </aside>
</template>
