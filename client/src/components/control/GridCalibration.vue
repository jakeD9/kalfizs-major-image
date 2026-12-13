<script setup lang="ts">
import type { GridSettings } from "../../lib/api";

const grid = defineModel<GridSettings>({ required: true });
const emit = defineEmits<{ apply: [settings: GridSettings] }>();
defineProps<{ busy: boolean }>();

const fields = [
  { key: "size", label: "Cell size", min: 8, max: 512 },
  { key: "thickness", label: "Thickness", min: 1, max: 8 },
  { key: "offset_x", label: "X offset", min: -4096, max: 4096 },
  { key: "offset_y", label: "Y offset", min: -4096, max: 4096 },
] as const;
const colors = ["white", "black", "red", "gold", "blue", "green"] as const;
</script>

<template>
  <form class="calibration" aria-label="Grid Calibration" @submit.prevent="emit('apply', grid)">
    <label class="grid-switch">
      Grid Calibration
      <input v-model="grid.enabled" type="checkbox" role="switch" />
    </label>
    <label v-for="field in fields" :key="field.key">
      {{ field.label }}
      <input v-model.number="grid[field.key]" type="number" :min="field.min" :max="field.max" required />
    </label>
    <fieldset>
      <legend>Color</legend>
      <input
        v-for="color in colors"
        :key="color"
        v-model="grid.color"
        type="radio"
        name="color"
        :value="color"
        :aria-label="color"
        :title="color"
      />
    </fieldset>
    <button class="primary-button" :disabled="busy">Apply grid</button>
  </form>
</template>
