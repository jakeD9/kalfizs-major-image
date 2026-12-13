<script setup lang="ts">
import "../styles/workshop.css";
</script>

<template>
  <main class="workshop">
    <header>
      <img src="./control/emblem.webp" alt="" />
      <strong>Kalfiz</strong>
      <span>Illusion Apparatus</span>
      <img class="lenses" src="./control/optics.webp" alt="" />
    </header>
    <section aria-live="polite">
      <slot />
    </section>
  </main>
</template>
