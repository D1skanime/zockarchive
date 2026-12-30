<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { ConflictAnalysisResult } from "@/__generated__";
import { configApi } from "@/services/api/config";
import { communityErrorKey } from "@/v2/components/Community/communityError";

const props = defineProps<{
  namespace: string;
  groupId: string;
  revision: number;
  generationId: number | null;
}>();
const { t } = useI18n();
const result = ref<ConflictAnalysisResult | null>(null);
const error = ref("");
const busy = ref(false);
let sequence = 0;
let timer: ReturnType<typeof setTimeout> | undefined;
function stop() {
  sequence++;
  if (timer) clearTimeout(timer);
  timer = undefined;
  busy.value = false;
}
async function update(request: number, method: "post" | "get") {
  try {
    const params = { namespace: props.namespace, group_id: props.groupId };
    const response =
      method === "post"
        ? await configApi.post<ConflictAnalysisResult>(
            "/metadata-catalog/curation/conflict-analysis",
            null,
            { params },
          )
        : await configApi.get<ConflictAnalysisResult>(
            "/metadata-catalog/curation/conflict-analysis",
            { params },
          );
    if (request !== sequence) return;
    result.value = response.data;
    if (["queued", "running"].includes(response.data.state)) {
      timer = setTimeout(() => void update(request, "get"), 2000);
    } else busy.value = false;
  } catch (cause) {
    if (request !== sequence) return;
    error.value = communityErrorKey(cause);
    busy.value = false;
  }
}
function start() {
  stop();
  error.value = "";
  result.value = null;
  busy.value = true;
  void update(sequence, "post");
}
watch(
  () => [props.namespace, props.groupId, props.revision, props.generationId],
  () => {
    stop();
    result.value = null;
    error.value = "";
  },
);
onBeforeUnmount(stop);
</script>

<template>
  <div class="d-flex flex-column ga-1">
    <ZABtn size="small" variant="text" :loading="busy" @click="start">{{
      t("community.analyze-group")
    }}</ZABtn>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <ZAAlert v-if="result?.state === 'failed'" type="error">{{
      t("intelligence.load-error")
    }}</ZAAlert>
    <ZAAlert
      v-if="
        result?.state === 'stale' ||
        (result?.state === 'ready' &&
          (result.revision !== revision ||
            result.generation_id !== generationId))
      "
      type="warning"
      >{{ t("community.stale") }}</ZAAlert
    >
    <template
      v-if="
        result?.state === 'ready' &&
        result.revision === revision &&
        result.generation_id === generationId
      "
    >
      <span
        >{{ t("community.catalog-identities") }}: {{ result.identities }}</span
      >
      <span
        >{{ t("community.possible-links") }}:
        {{ result.possible_local_links }}</span
      >
      <span
        >{{ t("community.recorded-catalog-evidence") }}:
        {{ result.recorded_catalog_evidence }}</span
      >
      <span>{{
        t(
          result.possible_scan_case
            ? "community.possible-scan-case"
            : "community.scan-use-unproven",
        )
      }}</span>
      <span v-if="result.snapshot_started_at"
        >{{ t("intelligence.date") }}:
        {{ new Date(result.snapshot_started_at).toLocaleString() }}</span
      >
    </template>
  </div>
</template>
