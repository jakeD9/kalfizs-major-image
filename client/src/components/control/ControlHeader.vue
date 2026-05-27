<script setup lang="ts">
import { faWandMagicSparkles } from "@fortawesome/free-solid-svg-icons";
import { FontAwesomeIcon } from "@fortawesome/vue-fontawesome";

import type { BootConfig } from "../../lib/config";

defineProps<{
  config: BootConfig;
}>();
</script>

<template>
  <header class="control-header">
    <div class="control-title">
      <span class="control-glyph" aria-hidden="true">
        <FontAwesomeIcon :icon="faWandMagicSparkles" />
      </span>
      <div>
        <p class="control-kicker">Kalfiz's Major Image</p>
        <h1>Map Grimoire</h1>
      </div>
    </div>

    <dl class="control-config" aria-label="Controller configuration">
      <div>
        <dt>Mode</dt>
        <dd>{{ config.runtimeMode }}</dd>
      </div>
      <div>
        <dt>Controller</dt>
        <dd>{{ config.controllerUrl }}</dd>
      </div>
      <div>
        <dt>Kiosk</dt>
        <dd>{{ config.kioskUrl }}</dd>
      </div>
    </dl>
  </header>
</template>
