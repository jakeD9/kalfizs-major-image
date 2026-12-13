<script setup lang="ts">
import { ref, watch } from "vue";

defineProps<{ activePath?: string | null }>();

const themes = {
  brass: "Brass Workshop",
  forest: "Field Notes",
  prism: "Prism Journal",
  night: "Midnight",
};

const theme = ref("brass");
try {
  const saved = localStorage.getItem("kalfiz-theme");
  if (saved && Object.keys(themes).includes(saved)) theme.value = saved;
} catch {
  // Storage can be disabled in private browsing.
}
document.documentElement.dataset.theme = theme.value;
watch(theme, (name) => {
  document.documentElement.dataset.theme = name;
  try {
    localStorage.setItem("kalfiz-theme", name);
  } catch {
    // Keep the selected theme for this session.
  }
});
</script>

<template>
  <header class="control-header">
    <h1><img src="./emblem.webp" alt="" />Kalfiz</h1>
    <span class="kicker">Illusion Apparatus</span>
    <img class="optics" src="./optics.webp" alt="" />
    <span class="projection" :title="activePath || ''" role="status">
      <span v-if="activePath" class="live-dot"></span>
      {{ activePath ? 'Projecting · ' + activePath.split('/').pop() : 'Display idle' }}
    </span>
    <select v-model="theme" aria-label="Color theme">
      <option v-for="(label, key) in themes" :key="key" :value="key">{{ label }}</option>
    </select>
  </header>
</template>
