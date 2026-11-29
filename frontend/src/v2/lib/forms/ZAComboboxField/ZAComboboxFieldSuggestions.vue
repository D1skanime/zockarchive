<script setup lang="ts">
defineProps<{
  suggestions: string[];
  activeIndex: number;
}>();
defineEmits<{
  (event: "pick", item: string): void;
  (event: "activate", index: number): void;
}>();
</script>

<template>
  <ul class="r-combobox-field__list">
    <!-- eslint-disable-next-line vuejs-accessibility/click-events-have-key-events, vuejs-accessibility/mouse-events-have-key-events, vuejs-accessibility/interactive-supports-focus -->
    <li
      v-for="(item, index) in suggestions"
      :key="item"
      role="option"
      class="r-combobox-field__item"
      :class="{ 'r-combobox-field__item--active': index === activeIndex }"
      :aria-selected="index === activeIndex"
      @mousedown.prevent
      @mouseenter="$emit('activate', index)"
      @click="$emit('pick', item)"
    >
      {{ item }}
    </li>
  </ul>
</template>

<style scoped>
.r-combobox-field__list {
  list-style: none;
  margin: 0;
  padding: 6px;
  overflow-x: hidden;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--r-color-border-strong) transparent;
  max-height: inherit;
}
.r-combobox-field__item {
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 13px;
  color: var(--r-color-fg-secondary);
  cursor: pointer;
  transition:
    background var(--r-motion-fast) var(--r-motion-ease-out),
    color var(--r-motion-fast) var(--r-motion-ease-out);
}
.r-combobox-field__item:hover,
.r-combobox-field__item--active {
  background: var(--r-color-surface);
  color: var(--r-color-fg);
}
</style>
