<script setup lang="ts">
import { ZAIcon, ZATooltip } from "@v2/lib";
import { useI18n } from "vue-i18n";

defineProps<{
  ids: Record<string, string>;
  deletable?: boolean;
  redownloadable?: boolean;
  redownloading?: boolean;
  mutationDisabled?: boolean;
  zoomAtMaximum: boolean;
  zoomAtMinimum: boolean;
  zoomPercent: number;
}>();

const emit = defineEmits<{
  delete: [];
  redownload: [];
}>();

const { t } = useI18n();
</script>

<template>
  <div class="r-v2-pdfv-toolbar">
    <ZATooltip :text="t('rom.pdf-toggle-sidebar')">
      <template #activator="{ props: activator }">
        <button
          :id="ids.sidebarToggle"
          v-bind="activator"
          type="button"
          class="r-v2-pdfv-toolbar__btn"
        >
          <ZAIcon icon="mdi-menu" size="18" />
        </button>
      </template>
    </ZATooltip>
    <span class="r-v2-pdfv-toolbar__sep" aria-hidden="true" />
    <ZATooltip :text="t('common.first-page')">
      <template #activator="{ props: activator }">
        <button
          :id="ids.firstPage"
          v-bind="activator"
          type="button"
          class="r-v2-pdfv-toolbar__btn"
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
          class="r-v2-pdfv-toolbar__btn r-v2-pdfv-toolbar__btn--step"
        >
          <ZAIcon icon="mdi-chevron-left" size="18" />
        </button>
      </template>
    </ZATooltip>
    <input
      :id="ids.pageNumber"
      type="number"
      class="r-v2-pdfv-toolbar__page-input"
      :aria-label="t('common.page')"
    />
    <span :id="ids.numPages" class="r-v2-pdfv-toolbar__page-total" />
    <ZATooltip :text="t('common.next-page')">
      <template #activator="{ props: activator }">
        <button
          :id="ids.nextPage"
          v-bind="activator"
          type="button"
          class="r-v2-pdfv-toolbar__btn r-v2-pdfv-toolbar__btn--step"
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
          class="r-v2-pdfv-toolbar__btn"
        >
          <ZAIcon icon="mdi-page-last" size="18" />
        </button>
      </template>
    </ZATooltip>
    <span class="r-v2-pdfv-toolbar__spacer" />
    <ZATooltip :text="t('common.zoom-out')">
      <template #activator="{ props: activator }">
        <button
          :id="ids.zoomOut"
          v-bind="activator"
          type="button"
          class="r-v2-pdfv-toolbar__btn"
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
          class="r-v2-pdfv-toolbar__btn"
          :aria-label="t('common.zoom-in')"
          :aria-disabled="zoomAtMaximum"
        >
          <ZAIcon icon="mdi-magnify-plus-outline" size="18" />
        </button>
      </template>
    </ZATooltip>
    <output
      class="r-v2-pdfv-toolbar__zoom-state"
      :aria-label="t('rom.pdf-zoom-state', { percent: zoomPercent })"
    >
      {{ t("rom.pdf-zoom-state", { percent: zoomPercent }) }}
    </output>
    <span class="r-v2-pdfv-toolbar__spacer" />
    <ZATooltip :text="t('rom.manual-download-local')">
      <template #activator="{ props: activator }">
        <button
          :id="ids.download"
          v-bind="activator"
          type="button"
          class="r-v2-pdfv-toolbar__btn"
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
          class="r-v2-pdfv-toolbar__btn"
          :class="{ 'r-v2-pdfv-toolbar__btn--loading': redownloading }"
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
          class="r-v2-pdfv-toolbar__btn r-v2-pdfv-toolbar__btn--danger"
          :aria-label="t('common.delete')"
          :disabled="mutationDisabled"
          @click="emit('delete')"
        >
          <ZAIcon icon="mdi-delete-outline" size="18" />
        </button>
      </template>
    </ZATooltip>
  </div>
</template>

<style scoped>
.r-v2-pdfv-toolbar {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 6px 10px;
}
.r-v2-pdfv-toolbar__sep {
  width: 1px;
  height: 18px;
  background: var(--r-color-border);
  margin: 0 6px;
}
.r-v2-pdfv-toolbar__spacer {
  flex: 1;
}
.r-v2-pdfv-toolbar__btn {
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
.r-v2-pdfv-toolbar__btn:hover {
  background: var(--r-color-surface-hover);
  color: var(--r-color-fg);
}
html[data-bp~="xs"] .r-v2-pdfv-toolbar__btn--step {
  display: none;
}
.r-v2-pdfv-toolbar__btn--danger {
  color: var(--r-color-danger);
}
.r-v2-pdfv-toolbar__btn--danger:hover {
  background: color-mix(in srgb, var(--r-color-danger) 14%, transparent);
  color: var(--r-color-danger);
}
.r-v2-pdfv-toolbar__btn--loading {
  opacity: 0.6;
  cursor: not-allowed;
}
.r-v2-pdfv-toolbar__btn--loading:hover {
  background: transparent;
  color: var(--r-color-fg-secondary);
}
.r-v2-pdfv-toolbar__page-input {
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
.r-v2-pdfv-toolbar__page-input::-webkit-outer-spin-button,
.r-v2-pdfv-toolbar__page-input::-webkit-inner-spin-button {
  -webkit-appearance: none;
  margin: 0;
}
.r-v2-pdfv-toolbar__page-input:focus {
  outline: none;
  border-color: var(--r-color-brand-primary);
}
.r-v2-pdfv-toolbar__page-total,
.r-v2-pdfv-toolbar__zoom-state {
  font-size: 12px;
  color: var(--r-color-fg-muted);
  font-variant-numeric: tabular-nums;
}
.r-v2-pdfv-toolbar__page-total {
  margin: 0 6px 0 4px;
}
.r-v2-pdfv-toolbar__zoom-state {
  min-width: 4.5rem;
  text-align: center;
}
</style>
