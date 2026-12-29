<script setup lang="ts">
import { ZAAlert } from "@v2/lib";
import { useI18n } from "vue-i18n";
import type { ReviewCaseDetail } from "@/__generated__";
import { filenameSuffix } from "@/v2/components/Intelligence/reviewPresentation";

defineProps<{ detail: ReviewCaseDetail }>();
const { t } = useI18n();
</script>

<template>
  <ZAAlert type="info">
    <strong>{{ t("intelligence.learning-feedback") }}</strong>
    <template v-if="detail.links.length">
      <div v-for="link in detail.links" :key="link.id" class="pt-2">
        <p>
          {{ t("intelligence.learning-target") }}:
          {{ link.selected_title ?? t("intelligence.unavailable") }}
        </p>
        <p>{{ t("intelligence.learning-source") }}: {{ link.source_name }}</p>
        <p>
          {{ t("intelligence.learning-reference") }}: {{ link.provider }} ·
          {{ link.provider_id }}
        </p>
      </div>
      <p class="pt-2">{{ t("intelligence.learning-local") }}</p>
    </template>
    <p v-else>{{ t("intelligence.learning-unavailable") }}</p>
    <p v-if="filenameSuffix(detail.case.file_name)" class="pt-2">
      {{
        t("intelligence.learning-hypothesis", {
          suffix: filenameSuffix(detail.case.file_name),
        })
      }}
    </p>
  </ZAAlert>
</template>
