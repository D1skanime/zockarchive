import { ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

/** Keep a small local cursor trail; a copied URL can always return to the first page. */
export function useCommunityPagination(
  cursorKey: string,
  filterKey: () => string,
  nextCursor: () => string | null | undefined,
) {
  const route = useRoute();
  const router = useRouter();
  const previousCursors = ref<string[]>([]);
  const currentCursor = () =>
    typeof route.query[cursorKey] === "string"
      ? (route.query[cursorKey] as string)
      : "";
  watch(filterKey, () => {
    previousCursors.value = [];
  });
  function nextPage() {
    const next = nextCursor();
    if (!next) return;
    previousCursors.value = [
      ...previousCursors.value.slice(-49),
      currentCursor(),
    ];
    void router.replace({ query: { ...route.query, [cursorKey]: next } });
  }
  function previousPage() {
    const previous = previousCursors.value.pop();
    if (previous === undefined) return;
    void router.replace({
      query: { ...route.query, [cursorKey]: previous || undefined },
    });
  }
  function firstPage() {
    previousCursors.value = [];
    void router.replace({ query: { ...route.query, [cursorKey]: undefined } });
  }
  return { previousCursors, nextPage, previousPage, firstPage };
}
