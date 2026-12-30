<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { CatalogConflictFacts } from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityConflictAnalysis from "@/v2/components/Community/CommunityConflictAnalysis.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";

const props = defineProps<{
  namespace: string;
  sourceKey: string;
  revision: number;
  generationId: number | null;
}>();
const { t } = useI18n();
const facts = ref<CatalogConflictFacts | null>(null);
const error = ref("");
const loading = ref(false);
let sequence = 0;
async function load() {
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  facts.value = null;
  try {
    const response = await configApi.get<CatalogConflictFacts>(
      "/metadata-catalog/curation/conflict-facts",
      { params: { namespace: props.namespace, source_key: props.sourceKey } },
    );
    if (request === sequence) facts.value = response.data;
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
watch(
  () => [props.namespace, props.sourceKey, props.revision, props.generationId],
  () => {
    sequence++;
    facts.value = null;
    error.value = "";
    loading.value = false;
  },
);
</script>

<template>
  <div class="d-flex flex-column ga-1">
    <ZABtn size="small" variant="text" :loading="loading" @click="load">
      {{ t("community.impact-facts") }}
    </ZABtn>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <template v-if="facts">
      <ZAAlert
        v-if="
          facts.revision !== revision || facts.generation_id !== generationId
        "
        type="warning"
        >{{ t("community.stale") }}</ZAAlert
      >
      <template v-else>
        <span>{{ t("community.remote-reach-unknown") }}</span>
        <CommunityConflictAnalysis
          v-if="facts.can_analyze_local && sourceKey.startsWith('identity:')"
          :namespace="namespace"
          :group-id="sourceKey.slice('identity:'.length)"
          :revision="revision"
          :generation-id="generationId"
        />
        <span v-if="facts.possible_local_link === true">{{
          t("community.local-link-present")
        }}</span>
        <span v-else-if="facts.possible_local_link === false">{{
          t("community.local-link-absent")
        }}</span>
        <span
          v-else-if="
            !facts.can_analyze_local || !sourceKey.startsWith('identity:')
          "
          >{{ t("community.local-link-unknown") }}</span
        >
        <span v-if="facts.recorded_member_count !== null"
          >{{ t("community.recorded-members") }}:
          {{ facts.recorded_member_count }}</span
        >
        <span
          >{{ t("intelligence.date") }}:
          {{ new Date(facts.calculated_at).toLocaleString() }}</span
        >
      </template>
    </template>
  </div>
</template>
