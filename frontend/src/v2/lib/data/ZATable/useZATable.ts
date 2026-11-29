import { computed, onBeforeUnmount, ref, watch } from "vue";
import type {
  ZATableColumn,
  ZATableProps,
  ZATableSortDir,
  ZATableSortPayload,
} from "./types";

type ZATableEmit<T> = {
  (event: "update:sort", payload: ZATableSortPayload): void;
  (event: "row:click", row: T): void;
};

/**
 * Resolves the table's presentation state and owns its one-time row-entry
 * lifecycle. The component keeps the generic public props, events, and slots.
 */
export function useZATable<T>(props: ZATableProps<T>, emit: ZATableEmit<T>) {
  const gridTemplate = computed(() =>
    props.columns.map((column) => column.width ?? "minmax(0, 1fr)").join(" "),
  );
  const gridStyle = computed(() => ({
    gridTemplateColumns: gridTemplate.value,
  }));
  const resolvedMinWidth = computed<string | undefined>(() => {
    const width = props.minWidth;
    if (width === undefined || width === null || width === "") return undefined;
    return typeof width === "number" ? `${width}px` : width;
  });
  const scrollStyle = computed(() =>
    resolvedMinWidth.value
      ? { "--r-table-min-w": resolvedMinWidth.value }
      : undefined,
  );
  const mobileStack = computed(() => resolvedMinWidth.value === undefined);
  const rowStyle = computed(() =>
    props.rowHeight ? { height: props.rowHeight } : undefined,
  );

  function rowKey(row: T, index: number): string | number {
    const key = props.itemKey;
    if (typeof key === "function") return key(row);
    const value = (row as Record<string, unknown>)[key];
    return (value as string | number | undefined) ?? index;
  }

  function rowClassFor(row: T): string | undefined {
    const rowClass = props.rowClass;
    return typeof rowClass === "function" ? rowClass(row) : rowClass;
  }

  function cellValue(row: T, key: string): unknown {
    return (row as Record<string, unknown>)[key] ?? "";
  }

  function handleSort(column: ZATableColumn) {
    if (!column.sortable) return;
    const nextDir: ZATableSortDir =
      props.sortKey === column.key && props.sortDir === "asc" ? "desc" : "asc";
    emit("update:sort", { key: column.key, dir: nextDir });
  }

  const hasEntered = ref(false);
  let enterTimer: ReturnType<typeof setTimeout> | undefined;
  watch(
    () => !props.loading && props.items.length > 0,
    (showing) => {
      if (showing && !hasEntered.value && enterTimer === undefined) {
        enterTimer = setTimeout(() => {
          hasEntered.value = true;
        }, 700);
      }
    },
    { immediate: true },
  );
  onBeforeUnmount(() => {
    if (enterTimer !== undefined) clearTimeout(enterTimer);
  });

  return {
    cellValue,
    gridStyle,
    handleSort,
    hasEntered,
    mobileStack,
    rowClassFor,
    rowKey,
    rowStyle,
    scrollStyle,
  };
}
