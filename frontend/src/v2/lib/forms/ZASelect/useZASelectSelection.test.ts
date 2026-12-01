import { describe, expect, it, vi } from "vitest";
import { computed, ref } from "vue";
import type {
  NormalisedItem,
  ZASelectEmits,
  ZASelectItemsState,
  ZASelectProps,
} from "./types";
import { useZASelectSelection } from "./useZASelectSelection";

const ownItems: NormalisedItem[] = [
  { raw: { value: "ps3" }, title: "PlayStation 3", value: "ps3" },
  { raw: { value: "switch" }, title: "Nintendo Switch", value: "switch" },
];

function itemsState(): ZASelectItemsState {
  const items = computed(() => ownItems);
  return {
    normalisedItems: items,
    filteredItems: items,
    selectedItems: computed(() => ownItems),
    hasSelection: computed(() => true),
    internalSearch: ref(""),
    setSearch: vi.fn(),
    isSelected: vi.fn(),
    valueOf: (value) =>
      value != null && typeof value === "object"
        ? (value as { value: unknown }).value
        : value,
    emitValueOf: (item) => item.value,
    valueRef: ref(null),
    measureRef: ref(null),
    visibleChips: items,
    overflowCount: computed(() => 0),
  };
}

function props(modelValue: unknown[]): ZASelectProps {
  return {
    items: ownItems,
    modelValue,
    multiple: true,
    showAllOption: true,
  };
}

describe("useZASelectSelection", () => {
  it("removes exactly one owned selection without touching sibling values or the menu", () => {
    const emit = vi.fn() as ZASelectEmits;
    const closeMenu = vi.fn();
    const selection = useZASelectSelection(
      props(["ps3", "switch", "igdb"]),
      emit,
      itemsState(),
      closeMenu,
    );

    selection.removeSelection("ps3");

    expect(emit).toHaveBeenCalledWith("update:modelValue", ["switch", "igdb"]);
    expect(closeMenu).not.toHaveBeenCalled();
  });

  it("clears only values owned by this select and reports the clear action", () => {
    const emit = vi.fn() as ZASelectEmits;
    const selection = useZASelectSelection(
      props(["ps3", "switch", "igdb"]),
      emit,
      itemsState(),
      vi.fn(),
    );

    selection.clear();

    expect(emit).toHaveBeenNthCalledWith(1, "update:modelValue", ["igdb"]);
    expect(emit).toHaveBeenNthCalledWith(2, "clear");
  });
});
