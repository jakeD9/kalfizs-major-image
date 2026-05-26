<script setup lang="ts">
import type { BootConfig } from "../../lib/config";

defineProps<{
  config: BootConfig;
  message: string;
  isError: boolean;
}>();
</script>

<template>
  <footer class="control-status">
    <div>
      <span class="status-pill"><span aria-hidden="true"></span>Administrative Mode</span>
      <span>{{ config.mediaRoot }}</span>
      <span>{{ config.mdnsHostname }}</span>
    </div>
    <p :class="{ error: isError }">{{ message }}</p>
  </footer>
</template>
