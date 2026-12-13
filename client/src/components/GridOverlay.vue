<script setup lang="ts">
import { computed } from "vue";

import type { GridSettings } from "../lib/api";

const props = defineProps<{ grid: GridSettings }>();
const gridColorMap: Record<GridSettings["color"], string> = {
  white: "rgba(255, 255, 255, 0.32)",
  black: "rgba(0, 0, 0, 0.46)",
  red: "rgba(255, 180, 171, 0.52)",
  gold: "rgba(255, 183, 125, 0.52)",
  blue: "rgba(125, 194, 255, 0.48)",
  green: "rgba(142, 220, 157, 0.48)",
};
const gridStyle = computed(() => {
  const grid = props.grid;
  const color = gridColorMap[grid.color] ?? gridColorMap.white;
  const thickness = `${grid.thickness}px`;
  return {
    backgroundImage: `linear-gradient(${color} ${thickness}, transparent ${thickness}), linear-gradient(90deg, ${color} ${thickness}, transparent ${thickness})`,
    backgroundSize: `${grid.size}px ${grid.size}px`,
    backgroundPosition: `${grid.offset_x}px ${grid.offset_y}px`,
  };
});
</script>

<template>
  <div v-if="grid.enabled" class="grid-overlay" :style="gridStyle" aria-hidden="true"></div>
</template>
