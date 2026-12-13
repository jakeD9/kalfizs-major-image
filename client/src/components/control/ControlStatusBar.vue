<script setup lang="ts">
import type { BootConfig } from "../../lib/config";

defineProps<{ config: BootConfig; message: string; isError: boolean }>();
</script>

<template>
  <footer class="control-status">
    <details>
      <summary>{{ config.mdnsHostname }}</summary>
      <div>
        <strong>{{ config.runtimeMode }} mode</strong>
        <span>Controller · {{ config.controllerUrl }}</span>
        <span>Kiosk · {{ config.kioskUrl }}</span>
        <span>Media · {{ config.mediaRoot }}</span>
      </div>
    </details>
    <span role="status" :class="{ error: isError }">{{ message }}</span>
  </footer>
</template>
