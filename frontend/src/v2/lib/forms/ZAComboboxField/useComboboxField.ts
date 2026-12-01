import { computed, ref, watch } from "vue";
import type { ComputedRef, Ref } from "vue";

interface ComboboxFieldProps {
  modelValue?: string[];
  items?: string[];
  noSuggestions?: boolean;
}

type ComboboxFieldEmit = (event: "update:modelValue", value: string[]) => void;

export interface ComboboxFieldState {
  chips: ComputedRef<string[]>;
  suggestions: ComputedRef<string[]>;
  hasSuggestions: ComputedRef<boolean>;
  query: Ref<string>;
  activeIndex: Ref<number>;
  commit: (raw: string) => void;
  removeAt: (index: number) => void;
  removeLast: () => void;
  clearAll: () => void;
  setQuery: (value: string) => void;
}

/** Keeps controlled chip data with local autocomplete state. */
export function useComboboxField(
  props: ComboboxFieldProps,
  emit: ComboboxFieldEmit,
): ComboboxFieldState {
  const query = ref("");
  const activeIndex = ref(-1);
  const chips = computed(() => props.modelValue ?? []);
  const suggestions = computed(() => {
    if (props.noSuggestions || !props.items?.length) return [];

    const normalizedQuery = query.value.trim().toLowerCase();
    const taken = new Set(chips.value.map((chip) => chip.toLowerCase()));
    return props.items.filter(
      (item) =>
        !taken.has(item.toLowerCase()) &&
        (normalizedQuery === "" ||
          item.toLowerCase().includes(normalizedQuery)),
    );
  });
  const hasSuggestions = computed(() => suggestions.value.length > 0);

  function commit(raw: string) {
    const trimmed = raw.trim();
    if (!trimmed) return;

    const parts = trimmed
      .split(",")
      .map((part) => part.trim())
      .filter(Boolean);
    if (!parts.length) return;

    const taken = new Set(chips.value.map((chip) => chip.toLowerCase()));
    const next = [...chips.value];
    for (const part of parts) {
      if (!taken.has(part.toLowerCase())) {
        next.push(part);
        taken.add(part.toLowerCase());
      }
    }

    if (next.length !== chips.value.length) emit("update:modelValue", next);
    query.value = "";
    activeIndex.value = -1;
  }

  function removeAt(index: number) {
    if (index < 0 || index >= chips.value.length) return;

    const next = chips.value.slice();
    next.splice(index, 1);
    emit("update:modelValue", next);
  }

  function removeLast() {
    if (chips.value.length) removeAt(chips.value.length - 1);
  }

  function clearAll() {
    if (!chips.value.length && !query.value) return;

    query.value = "";
    emit("update:modelValue", []);
  }

  function setQuery(value: string) {
    query.value = value;
    activeIndex.value = -1;
  }

  watch(suggestions, () => {
    activeIndex.value = -1;
  });

  return {
    chips,
    suggestions,
    hasSuggestions,
    query,
    activeIndex,
    commit,
    removeAt,
    removeLast,
    clearAll,
    setQuery,
  };
}
