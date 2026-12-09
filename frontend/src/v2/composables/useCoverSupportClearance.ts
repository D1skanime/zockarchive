import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";

/**
 * Keeps the support rail below any cover artwork that projects past the Hero.
 * The measured clearance belongs to the document geometry, not to either rail.
 */
export function useCoverSupportClearance() {
  const lowerElement = ref<HTMLElement | null>(null);
  const coverBottom = ref<number | null>(null);
  const supportClearance = ref(0);
  let lowerObserver: ResizeObserver | null = null;

  function updateSupportClearance() {
    const lower = lowerElement.value;
    if (!lower || coverBottom.value === null) {
      supportClearance.value = 0;
      return;
    }
    supportClearance.value = Math.max(
      0,
      coverBottom.value - lower.getBoundingClientRect().top,
    );
  }

  function updateCoverProjection(nextCoverBottom: number) {
    coverBottom.value = nextCoverBottom;
    void nextTick(updateSupportClearance);
  }

  const supportProjectionStyle = computed(() => ({
    "--r-det-support-cover-clearance": `${supportClearance.value}px`,
  }));

  onMounted(() => {
    lowerObserver = new ResizeObserver(() => updateSupportClearance());
    if (lowerElement.value) lowerObserver.observe(lowerElement.value);
    window.addEventListener("resize", updateSupportClearance);
  });

  onBeforeUnmount(() => {
    lowerObserver?.disconnect();
    lowerObserver = null;
    window.removeEventListener("resize", updateSupportClearance);
  });

  return {
    lowerElement,
    supportProjectionStyle,
    updateCoverProjection,
  };
}
