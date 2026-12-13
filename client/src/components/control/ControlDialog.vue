<script setup lang="ts">
import { faXmark } from "@fortawesome/free-solid-svg-icons";
import { FontAwesomeIcon } from "@fortawesome/vue-fontawesome";
import { ref, useId, watchPostEffect } from "vue";

const props = defineProps<{ open: boolean; title: string; description?: string }>();
const emit = defineEmits<{ close: []; submit: [] }>();
const dialog = ref<HTMLDialogElement>();
const titleId = useId();

watchPostEffect(() => {
  if (props.open) dialog.value?.showModal();
  else dialog.value?.close();
});
</script>

<template>
  <dialog ref="dialog" :aria-labelledby="titleId" @cancel.prevent="emit('close')" @click.self="emit('close')">
    <form @submit.prevent="emit('submit')">
      <header>
        <h2 :id="titleId">{{ title }}</h2>
        <button type="button" aria-label="Close" @click="emit('close')">
          <FontAwesomeIcon :icon="faXmark" />
        </button>
      </header>
      <p v-if="description">{{ description }}</p>
      <slot />
      <footer><slot name="footer" /></footer>
    </form>
  </dialog>
</template>
