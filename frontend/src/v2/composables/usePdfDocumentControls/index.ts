import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import type { GamepadButtonEventDetail } from "@/v2/composables/useGamepad";
import { useRightStickScroll } from "@/v2/composables/useRightStickScroll";

type PdfEventBus = {
  on: (
    event: "scalechanging",
    listener: (event: { scale: number }) => void,
  ) => void;
  off: (
    event: "scalechanging",
    listener: (event: { scale: number }) => void,
  ) => void;
};
type PdfApplication = {
  eventBus?: PdfEventBus;
  pdfViewer?: { container?: HTMLElement; currentScale?: number };
};
type PdfControlIds = { zoomIn: string; zoomOut: string };
type FocusChange = (active: boolean) => void;

const MIN_SCALE = 0.1;
const MAX_SCALE = 10;

/**
 * Keeps PDF.js state attached to its mounted application and scopes existing
 * gamepad mechanisms to the focused document, never to the detail page.
 */
export function usePdfDocumentControls(
  ids: PdfControlIds,
  onFocusChange: FocusChange,
) {
  const documentRegion = ref<HTMLElement>();
  const documentScrollContainer = ref<HTMLElement | null>(null);
  const documentActive = ref(false);
  const pdfReady = ref(false);
  const zoomScale = ref(1);
  const zoomOutDisabled = ref(false);
  const zoomInDisabled = ref(false);
  let pdfApplication: PdfApplication | undefined;
  let scaleListenerApplication: PdfApplication | undefined;
  let readinessRetryFrame: number | undefined;

  const zoomPercent = computed(() => Math.round(zoomScale.value * 100));
  const zoomAtMinimum = computed(
    () => zoomScale.value <= MIN_SCALE || zoomOutDisabled.value,
  );
  const zoomAtMaximum = computed(
    () => zoomScale.value >= MAX_SCALE || zoomInDisabled.value,
  );

  function setDocumentActive(active: boolean) {
    if (documentActive.value === active) return;
    documentActive.value = active;
    onFocusChange(active);
  }

  function syncZoomControlState() {
    zoomOutDisabled.value =
      (document.getElementById(ids.zoomOut) as HTMLButtonElement | null)
        ?.disabled ?? false;
    zoomInDisabled.value =
      (document.getElementById(ids.zoomIn) as HTMLButtonElement | null)
        ?.disabled ?? false;
  }

  function onScaleChanging(event: { scale: number }) {
    zoomScale.value = event.scale;
    void nextTick(syncZoomControlState);
  }

  function resetPdfApplication() {
    if (readinessRetryFrame !== undefined) {
      cancelAnimationFrame(readinessRetryFrame);
      readinessRetryFrame = undefined;
    }
    scaleListenerApplication?.eventBus?.off("scalechanging", onScaleChanging);
    scaleListenerApplication = undefined;
    pdfApplication = undefined;
    documentScrollContainer.value = null;
    pdfReady.value = false;
    zoomScale.value = 1;
    zoomOutDisabled.value = false;
    zoomInDisabled.value = false;
  }

  function afterCreated(application: PdfApplication) {
    resetPdfApplication();
    pdfApplication = application;
  }

  /**
   * vue3-pdf-app emits after-created before PDFViewerApplication.run(), so
   * PDF.js has not populated the event bus yet. pages-rendered is the first
   * library callback after opening the document. Bind there and retry a frame
   * when PDF.js has finished rendering but not exposed its viewer fields yet.
   */
  function attachReadyApplication(application: PdfApplication) {
    if (pdfApplication !== application) return;
    const eventBus = application.eventBus;
    const container = application.pdfViewer?.container;
    const currentScale = application.pdfViewer?.currentScale;
    if (!eventBus || !container || container.id !== "viewerContainer") {
      if (readinessRetryFrame === undefined) {
        readinessRetryFrame = requestAnimationFrame(() => {
          readinessRetryFrame = undefined;
          attachReadyApplication(application);
        });
      }
      return;
    }

    if (scaleListenerApplication !== application) {
      scaleListenerApplication?.eventBus?.off("scalechanging", onScaleChanging);
      eventBus.on("scalechanging", onScaleChanging);
      scaleListenerApplication = application;
    }
    documentScrollContainer.value = container;
    zoomScale.value = currentScale ?? 1;
    pdfReady.value = true;
    void nextTick(syncZoomControlState);
  }

  function pagesRendered(application: PdfApplication) {
    if (pdfApplication !== application) afterCreated(application);
    attachReadyApplication(application);
  }

  function activateDocumentRegion() {
    documentRegion.value?.focus();
    setDocumentActive(true);
  }

  function documentFocusOut() {
    void nextTick(() => {
      if (!documentRegion.value?.contains(document.activeElement)) {
        setDocumentActive(false);
      }
    });
  }

  function zoomControl(id: string) {
    const control = document.getElementById(id) as HTMLButtonElement | null;
    if (!control || control.disabled) return;
    control.click();
  }

  function onGamepadButton(event: Event) {
    const detail = (event as CustomEvent<GamepadButtonEventDetail>).detail;
    if (!documentActive.value) return;
    if (detail.name === "x") zoomControl(ids.zoomOut);
    if (detail.name === "y") zoomControl(ids.zoomIn);
  }

  useRightStickScroll(documentScrollContainer, documentActive);

  onMounted(() =>
    window.addEventListener("gamepad:buttondown", onGamepadButton),
  );
  onBeforeUnmount(() => {
    window.removeEventListener("gamepad:buttondown", onGamepadButton);
    resetPdfApplication();
    setDocumentActive(false);
  });

  return {
    activateDocumentRegion,
    afterCreated,
    documentFocusOut,
    documentRegion,
    pagesRendered,
    pdfReady,
    resetPdfApplication,
    setDocumentActive,
    zoomAtMaximum,
    zoomAtMinimum,
    zoomPercent,
  };
}
