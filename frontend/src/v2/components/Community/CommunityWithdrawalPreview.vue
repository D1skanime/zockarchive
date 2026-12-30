<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { CatalogWithdrawalPreview } from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityWithdrawalPublication from "@/v2/components/Community/CommunityWithdrawalPublication.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";

const props = defineProps<{
  namespace: string;
  generationId: number;
  evidenceKey: string;
  evidenceId?: number;
  reviewRevision?: number;
  reviewStatus?: string;
}>();
const { t } = useI18n();
const preview = ref<CatalogWithdrawalPreview | null>(null);
const loading = ref(false);
const error = ref("");
let sequence = 0;
async function load() {
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  preview.value = null;
  try {
    const response = await configApi.get<CatalogWithdrawalPreview>(
      "/metadata-catalog/curation/withdrawal-preview",
      {
        params: { namespace: props.namespace, evidence_key: props.evidenceKey },
      },
    );
    if (request === sequence) preview.value = response.data;
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
watch(
  () => [
    props.namespace,
    props.generationId,
    props.evidenceKey,
    props.reviewRevision,
  ],
  () => {
    sequence++;
    preview.value = null;
    loading.value = false;
    error.value = "";
  },
);
</script>

<template>
  <div class="d-flex flex-column ga-1">
    <ZABtn size="small" variant="text" :loading="loading" @click="load">{{
      t("community.withdrawal-preview")
    }}</ZABtn>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <template v-if="preview">
      <ZAAlert v-if="preview.generation_id !== generationId" type="warning">{{
        t("community.stale")
      }}</ZAAlert>
      <template v-else>
        <span>{{ t("community.withdrawal-no-change") }}</span>
        <span>{{ t("community.withdrawal-activation") }}</span>
        <span>{{ t("community.remote-reach-unknown") }}</span>
        <span>{{
          t(
            preview.possible_local_link === true
              ? "community.local-link-present"
              : preview.possible_local_link === false
                ? "community.local-link-absent"
                : "community.local-link-unknown",
          )
        }}</span>
        <span>{{ t("community.projection-unknown") }}</span>
        <CommunityWithdrawalPublication
          v-if="
            evidenceId &&
            reviewRevision &&
            reviewStatus === 'withdrawal_requested'
          "
          :namespace="namespace"
          :evidence-id="evidenceId"
          :review-revision="reviewRevision"
          :preview="preview"
        />
      </template>
    </template>
  </div>
</template>
