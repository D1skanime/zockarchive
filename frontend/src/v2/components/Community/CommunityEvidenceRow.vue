<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { useI18n } from "vue-i18n";
import type { CatalogEvidenceItem } from "@/__generated__";

defineProps<{ item: CatalogEvidenceItem }>();
const emit = defineEmits<{ open: [] }>();
const { t } = useI18n();
</script>

<template>
  <div class="d-flex flex-column ga-1">
    <strong
      >{{ item.catalog_title ?? item.catalog_id }} · {{ item.provider }}:
      {{ item.provider_id ?? t("intelligence.unavailable") }}</strong
    >
    <span
      >{{ item.platform }} ·
      {{ item.source_namespace ?? t("intelligence.unavailable") }} ·
      {{ t(`community.status-${item.review_status}`) }}</span
    >
    <span
      >{{ t("community.validity") }}:
      {{ t(`community.validity-${item.validity}`) }}</span
    >
    <span
      >{{ t("community.evidence-state") }}:
      {{
        item.state === "active"
          ? t("intelligence.active")
          : item.state === "tombstoned"
            ? t("intelligence.revoked")
            : item.state === "conflicted"
              ? t("community.status-conflicted")
              : t("intelligence.unavailable")
      }}</span
    >
    <ZABtn size="small" variant="text" @click="emit('open')">{{
      t("common.details")
    }}</ZABtn>
  </div>
</template>
