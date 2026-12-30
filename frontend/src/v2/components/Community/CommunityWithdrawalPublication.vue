<script setup lang="ts">
import { ZAAlert, ZABtn, ZACheckbox, ZATextField } from "@v2/lib";
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  CatalogCurationStatusResponse,
  CatalogWithdrawalPreview,
  PublicationResponse,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import { useConfirm } from "@/v2/composables/useConfirm";
import { createUuid } from "@/v2/utils/uuid";

const props = defineProps<{
  namespace: string;
  evidenceId: number;
  reviewRevision: number;
  preview: CatalogWithdrawalPreview;
}>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const confirm = useConfirm();
const canPublish = ref(false);
const releaseId = ref("");
const baseConfirmed = ref(false);
const busy = ref(false);
const error = ref(false);
const idempotencyKeys = new Map<string, string>();
void configApi
  .get<CatalogCurationStatusResponse>("/metadata-catalog/curation/status")
  .then(({ data }) => {
    canPublish.value = data.can_publish;
  })
  .catch(() => {
    canPublish.value = false;
  });
async function prepare() {
  if (!canPublish.value || !baseConfirmed.value || !releaseId.value.trim())
    return;
  const snapshot = [
    props.namespace,
    props.evidenceId,
    props.reviewRevision,
    props.preview.generation_id,
    props.preview.projection_version,
    props.preview.revision,
    props.preview.evidence_key,
    props.preview.calculated_at,
    releaseId.value.trim(),
  ] as const;
  if (
    !(await confirm({
      title: t("community.withdrawal-publication-title"),
      body: t("community.withdrawal-publication-confirm"),
      tone: "warning",
    }))
  )
    return;
  if (
    !baseConfirmed.value ||
    JSON.stringify(snapshot) !==
      JSON.stringify([
        props.namespace,
        props.evidenceId,
        props.reviewRevision,
        props.preview.generation_id,
        props.preview.projection_version,
        props.preview.revision,
        props.preview.evidence_key,
        props.preview.calculated_at,
        releaseId.value.trim(),
      ])
  )
    return;
  busy.value = true;
  error.value = false;
  try {
    const key = JSON.stringify(snapshot);
    const idempotencyKey = idempotencyKeys.get(key) ?? createUuid();
    idempotencyKeys.set(key, idempotencyKey);
    const result = (
      await configApi.post<PublicationResponse>(
        `/metadata-catalog/curation/evidence/${props.evidenceId}/withdrawal-publications`,
        {
          namespace: props.namespace,
          generation_id: props.preview.generation_id,
          projection_version: props.preview.projection_version,
          evidence_revision: props.preview.revision,
          review_revision: props.reviewRevision,
          evidence_key: props.preview.evidence_key,
          release_id: releaseId.value.trim(),
          base_public_confirmed: baseConfirmed.value,
          idempotency_key: idempotencyKey,
        },
      )
    ).data;
    await router.replace({
      query: { ...route.query, tab: "packages", publication: result.id },
    });
  } catch {
    error.value = true;
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <section v-if="canPublish" class="d-flex flex-column ga-2">
    <h4>{{ t("community.withdrawal-publication-title") }}</h4>
    <p>{{ t("community.withdrawal-publication-note") }}</p>
    <ZAAlert v-if="error" type="error">{{
      t("community.publication-action-error")
    }}</ZAAlert>
    <ZATextField
      v-model="releaseId"
      :label="t('community.publication-release-id')"
    />
    <ZACheckbox
      v-model="baseConfirmed"
      :label="t('community.publication-base-confirmation')"
    />
    <ZABtn
      :disabled="!baseConfirmed || !releaseId.trim()"
      :loading="busy"
      @click="prepare"
      >{{ t("community.publication-prepare") }}</ZABtn
    >
  </section>
</template>
