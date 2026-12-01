<script setup lang="ts">
import {
  autoUpdate,
  flip,
  offset as offsetMiddleware,
  shift,
  size as sizeMiddleware,
  useFloating,
} from "@floating-ui/vue";
import type { Placement } from "@floating-ui/vue";
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  useId,
} from "vue";
import ZAComboboxFieldInput from "./ZAComboboxFieldInput.vue";
import ZAComboboxFieldSuggestions from "./ZAComboboxFieldSuggestions.vue";
import { useComboboxField } from "./useComboboxField";

defineOptions({ inheritAttrs: false });
interface Props {
  modelValue?: string[];
  items?: string[];
  label?: string;
  placeholder?: string;
  prefixLabel?: "stacked" | "inline" | null;
  variant?: "outlined" | "filled" | "underlined" | "plain";
  density?: "default" | "comfortable" | "compact";
  hideDetails?: boolean;
  hint?: string;
  errorMessages?: string | string[];
  disabled?: boolean;
  closableChips?: boolean;
  noSuggestions?: boolean;
  clearable?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  modelValue: () => [],
  items: () => [],
  label: undefined,
  placeholder: undefined,
  prefixLabel: null,
  variant: "outlined",
  density: "default",
  hideDetails: false,
  hint: undefined,
  errorMessages: undefined,
  disabled: false,
  closableChips: true,
  noSuggestions: false,
  clearable: false,
});
const emit = defineEmits<{
  (event: "update:modelValue", value: string[]): void;
}>();

const inputId = useId();
const inputRef = ref<HTMLInputElement | null>(null);
const fieldRef = ref<HTMLElement | null>(null);
const panelRef = ref<HTMLElement | null>(null);
const isOpen = ref(false);
const {
  chips,
  suggestions,
  hasSuggestions,
  query,
  activeIndex,
  commit,
  removeAt,
  removeLast,
  clearAll: clearAllState,
  setQuery,
} = useComboboxField(props, emit);

const placement: Placement = "bottom-start";
const { floatingStyles } = useFloating(fieldRef, panelRef, {
  placement,
  strategy: "fixed",
  open: isOpen,
  transform: false,
  whileElementsMounted: autoUpdate,
  middleware: [
    offsetMiddleware(4),
    flip({ padding: 8 }),
    shift({ padding: 8 }),
    sizeMiddleware({
      apply({ rects, elements, availableHeight }) {
        Object.assign(elements.floating.style, {
          minWidth: `${rects.reference.width}px`,
          maxHeight: `${Math.min(280, availableHeight - 8)}px`,
        });
      },
      padding: 8,
    }),
  ],
});

const setInputRef = (element: HTMLInputElement | null) => {
  inputRef.value = element;
};
function openPanel() {
  if (!props.disabled && !props.noSuggestions) isOpen.value = true;
}
function closePanel() {
  isOpen.value = false;
  activeIndex.value = -1;
}
function onBlur() {
  if (query.value.trim()) commit(query.value);
  setTimeout(closePanel, 120);
}
function onInput(event: Event) {
  setQuery((event.target as HTMLInputElement).value);
  openPanel();
}
function onKeyDown(event: KeyboardEvent) {
  switch (event.key) {
    case "Enter":
      event.preventDefault();
      if (activeIndex.value >= 0 && suggestions.value[activeIndex.value]) {
        commit(suggestions.value[activeIndex.value]);
      } else if (query.value.trim()) {
        commit(query.value);
      }
      break;
    case ",":
      event.preventDefault();
      commit(query.value);
      break;
    case "Backspace":
      if (query.value === "") removeLast();
      break;
    case "ArrowDown":
      if (!hasSuggestions.value) return;
      event.preventDefault();
      activeIndex.value = (activeIndex.value + 1) % suggestions.value.length;
      openPanel();
      break;
    case "ArrowUp":
      if (!hasSuggestions.value) return;
      event.preventDefault();
      activeIndex.value =
        activeIndex.value <= 0
          ? suggestions.value.length - 1
          : activeIndex.value - 1;
      openPanel();
      break;
    case "Escape":
      event.preventDefault();
      closePanel();
      break;
  }
}
function pickSuggestion(item: string) {
  commit(item);
  nextTick(() => inputRef.value?.focus());
}
function clearAll() {
  clearAllState();
  nextTick(() => inputRef.value?.focus());
}
function onDocPointerDown(event: PointerEvent) {
  if (!isOpen.value) return;
  const target = event.target as Node | null;
  if (!target) return;
  if (fieldRef.value?.contains(target) || panelRef.value?.contains(target))
    return;
  closePanel();
}
onMounted(() =>
  document.addEventListener("pointerdown", onDocPointerDown, true),
);
onBeforeUnmount(() =>
  document.removeEventListener("pointerdown", onDocPointerDown, true),
);

const inlineLabelOn = computed(() => props.prefixLabel === "inline");
const stackedLabelOn = computed(() => props.prefixLabel === "stacked");
const showClear = computed(
  () =>
    props.clearable &&
    !props.disabled &&
    (chips.value.length > 0 || query.value.length > 0),
);
const errorList = computed<string[]>(() => {
  if (!props.errorMessages) return [];
  return Array.isArray(props.errorMessages)
    ? props.errorMessages
    : [props.errorMessages];
});
const hasError = computed(() => errorList.value.length > 0);
const showDetails = computed(
  () => !props.hideDetails && (hasError.value || !!props.hint),
);
</script>

<template>
  <div
    class="r-combobox-field"
    :class="[
      `r-combobox-field--variant-${variant}`,
      `r-combobox-field--density-${density}`,
      {
        'r-combobox-field--disabled': disabled,
        'r-combobox-field--error': hasError,
      },
    ]"
  >
    <!-- eslint-disable-next-line vuejs-accessibility/label-has-for -->
    <label
      v-if="stackedLabelOn && label"
      :for="inputId"
      class="r-combobox-field__label r-combobox-field__label--stacked"
      >{{ label }}</label
    >
    <label ref="fieldRef" :for="inputId" class="r-combobox-field__field">
      <span
        v-if="inlineLabelOn && label"
        class="r-combobox-field__label r-combobox-field__label--inline"
        >{{ label }}</span
      >
      <ZAComboboxFieldInput
        v-bind="$attrs"
        :chips="chips"
        :query="query"
        :input-id="inputId"
        :placeholder="placeholder"
        :disabled="disabled"
        :closable-chips="closableChips"
        :show-clear="showClear"
        :input-ref="setInputRef"
        @focus="openPanel"
        @blur="onBlur"
        @input="onInput"
        @keydown="onKeyDown"
        @remove="removeAt"
        @clear="clearAll"
      />
    </label>
    <Teleport to="body">
      <Transition name="r-combobox-pop">
        <div
          v-if="isOpen && hasSuggestions"
          ref="panelRef"
          class="r-combobox-field__panel"
          :style="floatingStyles"
          role="listbox"
        >
          <ZAComboboxFieldSuggestions
            :suggestions="suggestions"
            :active-index="activeIndex"
            @activate="activeIndex = $event"
            @pick="pickSuggestion"
          />
        </div>
      </Transition>
    </Teleport>
    <div
      v-if="showDetails"
      class="r-combobox-field__details"
      :class="{ 'r-combobox-field__details--error': hasError }"
    >
      <template v-if="hasError">{{ errorList[0] }}</template>
      <template v-else>{{ hint }}</template>
    </div>
  </div>
</template>

<style scoped>
.r-combobox-field {
  display: inline-flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  --r-cf-h: 40px;
  --r-cf-pad-x: 12px;
  --r-cf-radius: 8px;
  --r-cf-color: var(--r-color-brand-primary);
  color: var(--r-color-fg);
  font-family: inherit;
}
.r-combobox-field--density-default {
  --r-cf-h: 48px;
  --r-cf-pad-x: 14px;
}
.r-combobox-field--density-comfortable {
  --r-cf-h: 40px;
  --r-cf-pad-x: 12px;
}
.r-combobox-field--density-compact {
  --r-cf-h: 32px;
  --r-cf-pad-x: 10px;
  --r-cf-radius: 6px;
}
.r-combobox-field__label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: var(--r-font-weight-medium);
  line-height: 1.2;
  color: var(--r-color-fg-muted);
  transition: color var(--r-motion-fast) var(--r-motion-ease-out);
}
.r-combobox-field__label--stacked {
  align-self: flex-start;
  padding-inline-start: 2px;
  margin-bottom: 4px;
}
.r-combobox-field:not(.r-combobox-field--disabled):focus-within
  .r-combobox-field__label--stacked {
  color: var(--r-cf-color);
}
.r-combobox-field--error .r-combobox-field__label--stacked {
  color: var(--r-color-danger);
}
.r-combobox-field__label--inline {
  flex-shrink: 0;
  align-self: stretch;
  padding: 0 10px;
  background: var(--r-color-bg-elevated);
  border-right: 1px solid var(--r-color-border);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 11px;
  font-weight: var(--r-font-weight-bold);
  color: var(--r-color-fg-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  transition:
    background var(--r-motion-fast) var(--r-motion-ease-out),
    border-right-color var(--r-motion-fast) var(--r-motion-ease-out),
    color var(--r-motion-fast) var(--r-motion-ease-out);
}
.r-combobox-field:not(.r-combobox-field--disabled):focus-within
  .r-combobox-field__label--inline {
  border-right-color: var(--r-cf-color);
}
.r-combobox-field--error .r-combobox-field__label--inline {
  border-right-color: var(--r-color-danger);
}
.r-combobox-field__field {
  display: flex;
  align-items: stretch;
  min-height: var(--r-cf-h);
  border-radius: var(--r-cf-radius);
  background: transparent;
  border: 1px solid transparent;
  transition:
    background var(--r-motion-med) var(--r-motion-ease-out),
    border-color var(--r-motion-med) var(--r-motion-ease-out),
    box-shadow var(--r-motion-med) cubic-bezier(0.34, 1.56, 0.64, 1);
  cursor: text;
}
.r-combobox-field--variant-outlined .r-combobox-field__field {
  border-color: var(--r-color-border);
  background: var(--r-color-bg-elevated);
}
.r-combobox-field--variant-filled .r-combobox-field__field {
  border-color: transparent;
  background: var(--r-color-surface);
}
.r-combobox-field--variant-underlined .r-combobox-field__field {
  border-radius: 0;
  background: transparent;
  border-bottom: 1px solid var(--r-color-border);
}
.r-combobox-field--variant-plain .r-combobox-field__field {
  background: transparent;
  border-color: transparent;
}
.r-combobox-field--variant-outlined:not(.r-combobox-field--disabled)
  .r-combobox-field__field:hover {
  border-color: var(--r-color-border-strong);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--r-color-fg) 6%, transparent);
}
.r-combobox-field--variant-filled:not(.r-combobox-field--disabled)
  .r-combobox-field__field:hover {
  background: color-mix(
    in srgb,
    var(--r-cf-color) 8%,
    var(--r-color-surface-hover)
  );
}
.r-combobox-field--variant-underlined:not(.r-combobox-field--disabled)
  .r-combobox-field__field:hover {
  border-bottom-color: var(--r-color-border-strong);
}
.r-combobox-field--variant-outlined:not(.r-combobox-field--disabled)
  .r-combobox-field__field:focus-within,
.r-combobox-field--variant-filled:not(.r-combobox-field--disabled)
  .r-combobox-field__field:focus-within {
  border-color: var(--r-cf-color);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--r-cf-color) 22%, transparent);
}
.r-combobox-field--variant-filled:not(.r-combobox-field--disabled)
  .r-combobox-field__field:focus-within {
  background: color-mix(
    in srgb,
    var(--r-cf-color) 10%,
    var(--r-color-surface-hover)
  );
}
.r-combobox-field--error.r-combobox-field--variant-outlined
  .r-combobox-field__field,
.r-combobox-field--error.r-combobox-field--variant-filled
  .r-combobox-field__field {
  border-color: var(--r-color-danger) !important;
}
.r-combobox-field--error.r-combobox-field--variant-underlined
  .r-combobox-field__field {
  border-bottom-color: var(--r-color-danger);
}
.r-combobox-field--error .r-combobox-field__field:focus-within {
  box-shadow: 0 0 0 3px
    color-mix(in srgb, var(--r-color-danger) 22%, transparent) !important;
}
.r-combobox-field--disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.r-combobox-field--disabled .r-combobox-field__field {
  cursor: not-allowed;
}
.r-combobox-field__details {
  padding-inline: 4px;
  font-size: 11px;
  line-height: 1.3;
  color: var(--r-color-fg-muted);
  min-height: 14px;
  transition: color var(--r-motion-fast) var(--r-motion-ease-out);
}
.r-combobox-field__details--error {
  color: var(--r-color-danger);
}
.r-combobox-field__panel {
  position: fixed;
  z-index: var(--r-z-menu, 2500);
  background: var(--r-color-panel);
  border: 1px solid var(--r-color-panel-border);
  border-radius: 10px;
  box-shadow:
    0 20px 60px color-mix(in srgb, black 70%, transparent),
    0 4px 20px color-mix(in srgb, black 40%, transparent);
  backdrop-filter: blur(28px);
  color: var(--r-color-fg);
  font-family: var(--r-font-family-sans);
  overflow: hidden;
}
.r-combobox-pop-enter-from {
  opacity: 0;
  transform: translateY(-4px) scale(0.98);
}
.r-combobox-pop-enter-active {
  transition:
    opacity 140ms var(--r-motion-ease-out),
    transform 220ms cubic-bezier(0.34, 1.56, 0.64, 1);
  transform-origin: top center;
}
@media (prefers-reduced-motion: reduce) {
  .r-combobox-pop-enter-from {
    transform: none;
  }
  .r-combobox-pop-enter-active {
    transition: opacity 100ms linear;
  }
}
</style>
