<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { useI18n } from "vue-i18n";
import { formatBytes } from "@/utils";

defineProps<{
  disabled: boolean;
  selectedBytes: number;
  selectedCount: number;
  showTotal: boolean;
}>();
const emit = defineEmits<{ cancel: []; start: [] }>();
const { t } = useI18n();
</script>

<template>
  <div class="download-selection-footer">
    <ZABtn variant="text" @click="emit('cancel')">{{
      t("common.cancel")
    }}</ZABtn>
    <span v-if="showTotal" class="download-selection-footer__total"
      >{{ selectedCount }} {{ t("rom.files") }} ·
      {{ formatBytes(selectedBytes) }}</span
    >
    <ZABtn :disabled="disabled" @click="emit('start')">{{
      t("rom.download-add-to-queue")
    }}</ZABtn>
  </div>
</template>

<style scoped>
.download-selection-footer {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: var(--r-space-2);
  width: 100%;
}
.download-selection-footer__total {
  justify-self: center;
  color: var(--r-color-fg-muted);
  font-size: var(--r-font-size-sm);
}
html[data-bp~="xs"] .download-selection-footer {
  grid-template-columns: 1fr;
}
html[data-bp~="xs"] .download-selection-footer__total {
  justify-self: start;
}
html[data-bp~="xs"] .download-selection-footer :deep(.r-btn) {
  width: 100%;
}
</style>
