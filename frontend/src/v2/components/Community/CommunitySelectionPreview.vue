<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { useI18n } from "vue-i18n";
import type { EditorialSelectionResponse } from "@/__generated__";
import CommunityPublicationPreview from "@/v2/components/Community/CommunityPublicationPreview.vue";

defineProps<{ selection: EditorialSelectionResponse; busy: boolean }>();
defineEmits<{ confirm: [] }>();
const { t } = useI18n();
</script>

<template>
  <div
    v-if="
      selection.preview_counts &&
      selection.preview_revision === selection.revision
    "
    class="d-flex flex-column ga-1"
  >
    <strong
      >{{ t("intelligence.preview") }} ·
      {{
        selection.preview_action === "package_preview"
          ? t("community.package-candidate-preview")
          : selection.preview_action === "translation_assignment"
            ? t("community.assign-translation")
            : t("community.review-start")
      }}
      · {{ selection.preview_counts.eligible }}</strong
    >
    <p>
      {{
        t(
          selection.preview_action === "package_preview"
            ? "community.package-candidate-note"
            : "community.preview-safe",
        )
      }}
    </p>
    <span v-if="selection.preview_action === 'package_preview'"
      >{{ t("community.package-base-generation") }}:
      {{ selection.generation_id }}</span
    >
    <template v-if="selection.preview_counts.package_facts">
      <span
        v-for="(value, key) in selection.preview_counts.package_facts"
        :key="key"
      >
        {{ t(`community.package-fact-${key}`) }}: {{ value }}
      </span>
    </template>
    <span
      >{{ t("community.excluded") }}:
      {{ selection.preview_counts.excluded }}</span
    >
    <span
      >{{ t("community.conflicts") }}:
      {{
        selection.preview_counts.conflict_count ?? t("intelligence.unavailable")
      }}</span
    >
    <span
      >{{ t("community.individual-review") }}:
      {{
        selection.preview_counts.individual_review_count ??
        t("intelligence.unavailable")
      }}</span
    >
    <span v-for="sample in selection.preview_counts.samples" :key="sample">{{
      sample
    }}</span>
    <CommunityPublicationPreview
      v-if="
        selection.preview_action === 'package_preview' &&
        selection.state === 'ready'
      "
      :selection="selection"
    />
    <ZABtn
      v-if="selection.preview_action !== 'package_preview'"
      :loading="busy"
      @click="$emit('confirm')"
      >{{ t("community.job-confirm") }}</ZABtn
    >
  </div>
</template>
