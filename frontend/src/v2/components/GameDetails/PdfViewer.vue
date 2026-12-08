<script setup lang="ts">
// PdfViewer (v2) — wraps `vue3-pdf-app` with v2 chrome:
//
//   * Single bg-elevated panel hosts toolbar + canvas. The toolbar
//     shares the same surface as the PDF area (no internal divider /
//     bottom border) so the pane reads as one continuous panel.
//   * Plain <button> + ZAIcon + ZATooltip per toolbar action — vue3-pdf-app
//     wires controls by `id`, so raw buttons keep that contract while
//     the v2 visual is owned by our scoped CSS.
import { ZAIcon, ZATooltip } from "@v2/lib";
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
import { usePdfDocumentControls } from "@/v2/composables/usePdfDocumentControls";
import { useThemeMode } from "@/v2/composables/useThemeMode";

defineProps<{
  pdfUrl: string;
  /** Show a danger-tinted delete button at the end of the toolbar. */
  deletable?: boolean;
  /** Show a re-download button (next to Download) when a scraped source
   *  URL exists for this manual. */
  redownloadable?: boolean;
  /** Drive the re-download button's loading/disabled state. */
  redownloading?: boolean;
  /** Disable owned manual mutations while another mutation is pending. */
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

// IDs the library reaches for to wire up the custom toolbar.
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

/**
 * vue3-pdf-app measures its canvas during mount. A PDF pane may still be
 * hidden or flex-sized at that point, which leaves PDF.js with its fallback
 * 300x150 canvas. Remount only after a non-zero layout and notify the
 * existing viewer when a tab, dialog, or responsive layout makes it visible.
 */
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

onBeforeUnmount(() => {
  resizeObserver?.disconnect();
});

watch(pdfTheme, () => refreshAfterLayout());
</script>

<template>
  <div class="r-v2-pdfv">
    <div class="r-v2-pdfv__toolbar">
      <ZATooltip :text="t('rom.pdf-toggle-sidebar')">
        <template #activator="{ props: activator }">
          <button
            :id="ids.sidebarToggle"
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn"
          >
            <ZAIcon icon="mdi-menu" size="18" />
          </button>
        </template>
      </ZATooltip>

      <span class="r-v2-pdfv__sep" aria-hidden="true" />

      <ZATooltip :text="t('common.first-page')">
        <template #activator="{ props: activator }">
          <button
            :id="ids.firstPage"
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn"
          >
            <ZAIcon icon="mdi-page-first" size="18" />
          </button>
        </template>
      </ZATooltip>

      <ZATooltip :text="t('common.previous-page')">
        <template #activator="{ props: activator }">
          <button
            :id="ids.previousPage"
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn r-v2-pdfv__btn--step"
          >
            <ZAIcon icon="mdi-chevron-left" size="18" />
          </button>
        </template>
      </ZATooltip>

      <input
        :id="ids.pageNumber"
        type="number"
        class="r-v2-pdfv__page-input"
        :aria-label="t('common.page')"
      />
      <span :id="ids.numPages" class="r-v2-pdfv__page-total" />

      <ZATooltip :text="t('common.next-page')">
        <template #activator="{ props: activator }">
          <button
            :id="ids.nextPage"
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn r-v2-pdfv__btn--step"
          >
            <ZAIcon icon="mdi-chevron-right" size="18" />
          </button>
        </template>
      </ZATooltip>

      <ZATooltip :text="t('common.last-page')">
        <template #activator="{ props: activator }">
          <button
            :id="ids.lastPage"
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn"
          >
            <ZAIcon icon="mdi-page-last" size="18" />
          </button>
        </template>
      </ZATooltip>

      <span class="r-v2-pdfv__spacer" />

      <ZATooltip :text="t('common.zoom-out')">
        <template #activator="{ props: activator }">
          <button
            :id="ids.zoomOut"
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn"
            :aria-label="t('common.zoom-out')"
            :aria-disabled="zoomAtMinimum"
          >
            <ZAIcon icon="mdi-magnify-minus-outline" size="18" />
          </button>
        </template>
      </ZATooltip>

      <ZATooltip :text="t('common.zoom-in')">
        <template #activator="{ props: activator }">
          <button
            :id="ids.zoomIn"
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn"
            :aria-label="t('common.zoom-in')"
            :aria-disabled="zoomAtMaximum"
          >
            <ZAIcon icon="mdi-magnify-plus-outline" size="18" />
          </button>
        </template>
      </ZATooltip>

      <output
        class="r-v2-pdfv__zoom-state"
        :aria-label="t('rom.pdf-zoom-state', { percent: zoomPercent })"
      >
        {{ t("rom.pdf-zoom-state", { percent: zoomPercent }) }}
      </output>

      <span class="r-v2-pdfv__spacer" />

      <ZATooltip :text="t('rom.manual-download-local')">
        <template #activator="{ props: activator }">
          <button
            :id="ids.download"
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn"
            :aria-label="t('rom.manual-download-local')"
          >
            <ZAIcon icon="mdi-download" size="18" />
          </button>
        </template>
      </ZATooltip>

      <ZATooltip v-if="redownloadable" :text="t('rom.manual-refresh-source')">
        <template #activator="{ props: activator }">
          <button
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn"
            :class="{ 'r-v2-pdfv__btn--loading': redownloading }"
            :aria-label="t('rom.manual-refresh-source')"
            :disabled="redownloading || mutationDisabled"
            @click="emit('redownload')"
          >
            <ZAIcon icon="mdi-cloud-download-outline" size="18" />
          </button>
        </template>
      </ZATooltip>

      <ZATooltip v-if="deletable" :text="t('common.delete')">
        <template #activator="{ props: activator }">
          <button
            v-bind="activator"
            type="button"
            class="r-v2-pdfv__btn r-v2-pdfv__btn--danger"
            :aria-label="t('common.delete')"
            :disabled="mutationDisabled"
            @click="emit('delete')"
          >
            <ZAIcon icon="mdi-delete-outline" size="18" />
          </button>
        </template>
      </ZATooltip>
    </div>

    <p class="r-v2-pdfv__input-hint">
      {{ t("rom.pdf-controls-hint") }}
    </p>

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
  /* Fills the parent container exactly — height comes from the chain
     `.r-v2-det__panel → .r-v2-media → .r-v2-media__panel →
     .r-v2-manual__viewer`, all flex-sized. The viewer never overflows
     so the only visible scroll is the PDF's own internal one. */
  height: 100%;
}

/* Toolbar inherits the parent's bg-elevated — no separate background
   or divider so the surface reads as one continuous panel. */
.r-v2-pdfv__toolbar {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 6px 10px;
}
.r-v2-pdfv__sep {
  width: 1px;
  height: 18px;
  background: var(--r-color-border);
  margin: 0 6px;
}
.r-v2-pdfv__spacer {
  flex: 1;
}

.r-v2-pdfv__btn {
  appearance: none;
  background: transparent;
  border: 0;
  cursor: pointer;
  padding: 6px;
  border-radius: var(--r-radius-md);
  color: var(--r-color-fg-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-family: inherit;
  transition:
    background var(--r-motion-fast) var(--r-motion-ease-out),
    color var(--r-motion-fast) var(--r-motion-ease-out);
}
.r-v2-pdfv__btn:hover {
  background: var(--r-color-surface-hover);
  color: var(--r-color-fg);
}

/* vue3-pdf-app wires its controls by `id` on mount and gives up on the whole
   viewer when one is missing, so the page-step buttons are always rendered and
   only hidden on the narrowest toolbar (first/last page still cover it). */
html[data-bp~="xs"] .r-v2-pdfv__btn--step {
  display: none;
}
/* Danger variant — Delete sits at the end of the toolbar, so it takes
   a danger-tinted foreground + hover so the destructive action reads
   different from the navigation/zoom siblings. */
.r-v2-pdfv__btn--danger {
  color: var(--r-color-danger);
}
.r-v2-pdfv__btn--danger:hover {
  background: color-mix(in srgb, var(--r-color-danger) 14%, transparent);
  color: var(--r-color-danger);
}
.r-v2-pdfv__btn--loading {
  opacity: 0.6;
  cursor: not-allowed;
}
.r-v2-pdfv__btn--loading:hover {
  background: transparent;
  color: var(--r-color-fg-secondary);
}

.r-v2-pdfv__page-input {
  width: 48px;
  text-align: center;
  background: transparent;
  border: 1px solid var(--r-color-border-strong);
  border-radius: var(--r-radius-sm);
  color: var(--r-color-fg);
  font-family: inherit;
  font-size: 12px;
  padding: 2px 4px;
  margin-left: 6px;
  -moz-appearance: textfield;
  appearance: textfield;
  transition: border-color var(--r-motion-fast) var(--r-motion-ease-out);
}
.r-v2-pdfv__page-input::-webkit-outer-spin-button,
.r-v2-pdfv__page-input::-webkit-inner-spin-button {
  -webkit-appearance: none;
  margin: 0;
}
.r-v2-pdfv__page-input:focus {
  outline: none;
  border-color: var(--r-color-brand-primary);
}
.r-v2-pdfv__page-total {
  font-size: 12px;
  color: var(--r-color-fg-muted);
  margin: 0 6px 0 4px;
  font-variant-numeric: tabular-nums;
}

.r-v2-pdfv__zoom-state {
  min-width: 4.5rem;
  color: var(--r-color-fg-muted);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  text-align: center;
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
  /* Fills remaining height after the toolbar via flex. min-height: 0
     lets the canvas shrink below its intrinsic content size (PDF.js
     would otherwise force the wrap to grow indefinitely). */
  flex: 1;
  min-height: 0;
  min-width: 0;
}
.r-v2-pdfv__app {
  height: 100%;
}

/* vue3-pdf-app paints its own canvas chrome via this CSS variable.
   Override with v2 tokens so the canvas blends with the surrounding
   bg-elevated container — no visible seam between toolbar and canvas. */
.r-v2-pdfv__viewer :deep(.pdf-app.dark),
.r-v2-pdfv__viewer :deep(.pdf-app.light) {
  --pdf-app-background-color: var(--r-color-bg-elevated) !important;
}
</style>
