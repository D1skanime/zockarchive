<script setup lang="ts">
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
} from "vue";
import VuePdfApp from "vue3-pdf-app";
import { useI18n } from "vue-i18n";
import PdfViewerToolbar from "@/v2/components/GameDetails/PdfViewerToolbar.vue";
import { usePdfDocumentControls } from "@/v2/composables/usePdfDocumentControls";
import { useThemeMode } from "@/v2/composables/useThemeMode";

defineProps<{
  pdfUrl: string;
  deletable?: boolean;
  redownloadable?: boolean;
  redownloading?: boolean;
  mutationDisabled?: boolean;
}>();
const emit = defineEmits<{
  delete: [];
  redownload: [];
  "document-focus-change": [active: boolean];
}>();
const { t } = useI18n();
const { isLight } = useThemeMode();
const pdfTheme = computed<"light" | "dark">(() =>
  isLight.value ? "light" : "dark",
);
const ids = {
  sidebarToggle: "sidebarToggleId",
  pageNumber: "pageNumberId",
  numPages: "numPagesId",
  zoomIn: "zoomInId",
  zoomOut: "zoomOutId",
  firstPage: "firstPageId",
  previousPage: "previousPageId",
  nextPage: "nextPageId",
  lastPage: "lastPageId",
  download: "downloadId",
};
const viewer = ref<HTMLElement>();
const viewerKey = ref(0);
let resizeObserver: ResizeObserver | undefined;
let lastSize = "";
const {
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
} = usePdfDocumentControls(ids, (active) =>
  emit("document-focus-change", active),
);

function refreshAfterLayout() {
  const element = viewer.value;
  if (!element || !element.clientWidth || !element.clientHeight) return;
  const size = `${element.clientWidth}x${element.clientHeight}`;
  if (size !== lastSize) {
    lastSize = size;
    resetPdfApplication();
    viewerKey.value += 1;
  }
  void nextTick(() => window.dispatchEvent(new Event("resize")));
}
onMounted(() => {
  if (typeof ResizeObserver !== "undefined") {
    resizeObserver = new ResizeObserver(() => refreshAfterLayout());
    if (viewer.value) resizeObserver.observe(viewer.value);
  }
  refreshAfterLayout();
});
onBeforeUnmount(() => resizeObserver?.disconnect());
watch(pdfTheme, () => refreshAfterLayout());
</script>

<template>
  <div class="r-v2-pdfv">
    <PdfViewerToolbar
      :ids="ids"
      :deletable="deletable"
      :redownloadable="redownloadable"
      :redownloading="redownloading"
      :mutation-disabled="mutationDisabled"
      :zoom-at-maximum="zoomAtMaximum"
      :zoom-at-minimum="zoomAtMinimum"
      :zoom-percent="zoomPercent"
      @delete="emit('delete')"
      @redownload="emit('redownload')"
    />
    <p class="r-v2-pdfv__input-hint">{{ t("rom.pdf-controls-hint") }}</p>
    <div
      ref="documentRegion"
      class="r-v2-pdfv__document-region"
      :aria-label="t('rom.pdf-document-region')"
      :aria-busy="!pdfReady"
      role="document"
      tabindex="0"
      @focusin="setDocumentActive(true)"
      @focusout="documentFocusOut"
      @pointerdown="activateDocumentRegion"
    >
      <div ref="viewer" class="r-v2-pdfv__viewer">
        <VuePdfApp
          :key="viewerKey"
          :id-config="ids"
          :config="{ toolbar: false }"
          :theme="pdfTheme"
          :pdf="pdfUrl"
          class="r-v2-pdfv__app"
          @after-created="afterCreated"
          @pages-rendered="pagesRendered"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.r-v2-pdfv {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.r-v2-pdfv__input-hint {
  margin: 0;
  padding: 0 var(--r-space-3) var(--r-space-2);
  color: var(--r-color-fg-muted);
  font-size: 12px;
}
.r-v2-pdfv__document-region {
  display: flex;
  flex: 1;
  min-height: 0;
  min-width: 0;
}
html[data-input~="key"] .r-v2-pdfv__document-region:focus,
html[data-input~="pad"] .r-v2-pdfv__document-region:focus {
  outline: 2px solid var(--r-color-brand-primary);
  outline-offset: -2px;
}
.r-v2-pdfv__viewer {
  flex: 1;
  min-height: 0;
  min-width: 0;
}
.r-v2-pdfv__app {
  height: 100%;
}
.r-v2-pdfv__viewer :deep(.pdf-app.dark),
.r-v2-pdfv__viewer :deep(.pdf-app.light) {
  --pdf-app-background-color: var(--r-color-bg-elevated) !important;
}
</style>
