<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { useI18n } from "vue-i18n";
import type { EditorialSelectionResponse } from "@/__generated__";

defineProps<{ selection: EditorialSelectionResponse; busy: boolean }>();
const emit = defineEmits<{ retry: [] }>();
const { t } = useI18n();
</script>

<template>
  <p>
    {{
      t("intelligence.selected-count", {
        count: selection.selected_count,
      })
    }}
  </p>
  <p v-if="selection.state === 'building' || selection.state === 'validating'">
    {{ t("intelligence.selection-building") }} ·
    {{ selection.processed_count }}
  </p>
  <p v-else-if="selection.state === 'previewing'">
    {{ t("community.selection-previewing") }} ·
    {{ selection.processed_count }}
  </p>
  <ZAAlert
    v-else-if="['stale', 'expired'].includes(selection.state)"
    type="warning"
    >{{ t("community.stale") }}</ZAAlert
  >
  <ZAAlert v-else-if="selection.state === 'failed'" type="error">{{
    t(
      selection.error_code === "selection_limit_exceeded"
        ? "community.selection-limit"
        : "intelligence.load-error",
    )
  }}</ZAAlert>
  <ZABtn
    v-if="
      ['failed', 'building', 'validating', 'previewing'].includes(
        selection.state,
      ) && selection.error_code !== 'selection_limit_exceeded'
    "
    variant="text"
    :loading="busy"
    @click="emit('retry')"
    >{{ t("common.refresh") }}</ZABtn
  >
</template>
