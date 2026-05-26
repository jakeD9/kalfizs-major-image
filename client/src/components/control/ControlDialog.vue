<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    open: boolean;
    title: string;
    description?: string;
    titleId?: string;
    size?: "sm" | "md";
  }>(),
  {
    description: "",
    titleId: "",
    size: "sm",
  },
);

const emit = defineEmits<{
  close: [];
  submit: [];
}>();

const resolvedTitleId = computed(() => props.titleId || `control-dialog-${props.title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`);
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="control-dialog-overlay"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="resolvedTitleId"
      @click.self="emit('close')"
    >
      <form class="control-dialog" :class="`control-dialog-${size}`" @submit.prevent="emit('submit')">
        <div class="control-dialog-rule" aria-hidden="true"></div>
        <header class="control-dialog-header">
          <div>
            <h2 :id="resolvedTitleId">{{ title }}</h2>
            <p v-if="description">{{ description }}</p>
          </div>
          <button class="icon-button" type="button" :aria-label="`Close ${title} dialog`" @click="emit('close')">×</button>
        </header>

        <div class="control-dialog-body">
          <slot></slot>
        </div>

        <footer class="control-dialog-footer">
          <slot name="footer"></slot>
        </footer>
      </form>
    </div>
  </Teleport>
</template>
