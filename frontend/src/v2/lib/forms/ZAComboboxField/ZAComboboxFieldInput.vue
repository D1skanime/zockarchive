<script setup lang="ts">
import type { ComponentPublicInstance } from "vue";
import ZABtn from "../../primitives/ZABtn/ZABtn.vue";
import ZATag from "../../primitives/ZATag/ZATag.vue";

defineOptions({ inheritAttrs: false });
defineEmits<{
  (event: "focus"): void;
  (event: "blur"): void;
  (event: "input", value: Event): void;
  (event: "keydown", value: KeyboardEvent): void;
  (event: "remove", index: number): void;
  (event: "clear"): void;
}>();

const props = defineProps<{
  chips: string[];
  query: string;
  inputId: string;
  placeholder?: string;
  disabled: boolean;
  closableChips: boolean;
  showClear: boolean;
  inputRef: (element: HTMLInputElement | null) => void;
}>();

const bindInputRef = (element: Element | ComponentPublicInstance | null) => {
  props.inputRef(element instanceof HTMLInputElement ? element : null);
};
</script>

<template>
  <div class="r-combobox-field__chips">
    <ZATag
      v-for="(chip, index) in chips"
      :key="`${index}-${chip}`"
      class="r-combobox-field__chip"
      tone="brand"
      size="small"
      :text="chip"
    >
      <template v-if="closableChips" #append>
        <ZABtn
          type="button"
          icon="mdi-close"
          size="x-small"
          class="r-combobox-field__chip-close"
          tabindex="-1"
          aria-label="Remove"
          @mousedown.prevent
          @click.stop="$emit('remove', index)"
        />
      </template>
    </ZATag>
    <input
      :id="inputId"
      :ref="bindInputRef"
      v-bind="$attrs"
      type="text"
      class="r-combobox-field__input"
      :value="query"
      :placeholder="!chips.length ? placeholder : undefined"
      :disabled="disabled"
      @focus="$emit('focus')"
      @blur="$emit('blur')"
      @input="$emit('input', $event)"
      @keydown="$emit('keydown', $event)"
    />
  </div>
  <ZABtn
    v-if="showClear"
    type="button"
    icon="mdi-close-circle"
    size="x-small"
    class="r-combobox-field__clear"
    tabindex="-1"
    aria-label="Clear"
    @mousedown.prevent
    @click.stop="$emit('clear')"
  />
</template>

<style scoped>
.r-combobox-field__chips {
  flex: 1;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
  padding: 6px var(--r-cf-pad-x);
  min-width: 0;
}
.r-combobox-field__chip-close {
  appearance: none;
  background: transparent;
  border: 0;
  margin-left: 2px;
  margin-right: -4px;
  padding: 1px;
  height: auto;
  min-height: 0;
  display: inline-grid;
  place-items: center;
  border-radius: 3px;
  color: inherit;
  opacity: 0.7;
  cursor: pointer;
  transition: opacity var(--r-motion-fast) var(--r-motion-ease-out);
}
.r-combobox-field__chip-close:hover {
  opacity: 1;
  background: color-mix(in srgb, currentColor 18%, transparent);
}
.r-combobox-field__input {
  flex: 1;
  min-width: 80px;
  border: 0;
  outline: 0;
  background: transparent;
  font: inherit;
  color: var(--r-color-fg);
  padding: 2px 0;
}
.r-combobox-field__input::placeholder {
  color: var(--r-color-fg-muted);
}
.r-combobox-field__clear {
  appearance: none;
  background: transparent;
  border: 0;
  padding: 2px;
  height: auto;
  min-height: 0;
  margin-right: var(--r-cf-pad-x);
  align-self: center;
  cursor: pointer;
  color: var(--r-color-fg-muted);
  border-radius: 50%;
  display: inline-grid;
  place-items: center;
  flex-shrink: 0;
  transition:
    color var(--r-motion-fast) var(--r-motion-ease-out),
    background var(--r-motion-fast) var(--r-motion-ease-out),
    transform var(--r-motion-fast) cubic-bezier(0.34, 1.56, 0.64, 1);
}
.r-combobox-field__clear:hover {
  color: var(--r-cf-color);
  transform: scale(1.2);
}
.r-combobox-field__clear:active {
  transform: scale(0.92);
}
:global(.r-combobox-field--disabled) .r-combobox-field__input {
  cursor: not-allowed;
}
</style>
