<script setup lang="ts">
import { ZABtn, ZATextField } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { ScannablePlatformSchema } from "@/__generated__/models/ScannablePlatformSchema";
import FolderStructureReview from "@/v2/components/Scan/FolderStructureReview.vue";
import ScanFolderPicker from "@/v2/components/Scan/ScanFolderPicker.vue";
import { useScanFolderReview } from "@/v2/composables/useScanFolderReview";
import storageApi from "@/v2/data/adapters/legacy/services/api/storage";
import type { SubfolderScanRequest } from "@/v2/data/contracts";

const props = defineProps<{
  platform?: ScannablePlatformSchema;
  disabled: boolean;
  scanError: string | null;
}>();
const emit = defineEmits<{ scan: [selection: SubfolderScanRequest] }>();
const { t } = useI18n();
const scope = ref("");
const mapping = ref<
  Awaited<ReturnType<typeof storageApi.getMapping>>["data"] | null
>(null);
const pickerReady = ref(false);
const mappingError = ref(false);
const stale = ref(false);
let epoch = 0;
watch(
  () => props.platform?.id,
  async (id) => {
    const current = ++epoch;
    mapping.value = null;
    pickerReady.value = false;
    mappingError.value = false;
    stale.value = false;
    scope.value = "";
    if (!id || id < 1) return;
    try {
      const result = (await storageApi.getMapping(id)).data;
      if (current === epoch && result.active) mapping.value = result;
      else if (current === epoch) mappingError.value = true;
    } catch {
      if (current === epoch) mappingError.value = true;
    }
  },
  { immediate: true },
);
const binding = computed(() =>
  mapping.value && pickerReady.value
    ? {
        mappingId: mapping.value.id,
        revision: mapping.value.version,
        scope: scope.value,
      }
    : null,
);
const review = useScanFolderReview(binding);
const { inventory, cases, loading, error, pending } = review;
const { candidatePage, candidateNext, candidateHistory } = review;
const conflictMessage = computed(() => {
  const keys: Record<string, string> = {
    "scan-active": "scan.folder-panel-conflict-active",
    "request-conflict": "scan.folder-panel-conflict-request",
    "invalid-command": "scan.folder-panel-conflict-command",
    "storage-content-missing": "scan.folder-panel-content-missing",
    "inventory-candidate-missing": "scan.folder-panel-candidate-missing",
    "inventory-conflict-open": "scan.folder-panel-conflict-open",
  };
  return keys[props.scanError ?? ""];
});
watch(
  () => props.scanError,
  (value) => {
    if (value === "inventory-stale") stale.value = true;
  },
  { immediate: true },
);
async function refresh() {
  await review.load();
  if (inventory.value && !error.value) stale.value = false;
}
function scan() {
  if (
    !props.platform ||
    !mapping.value ||
    !pickerReady.value ||
    !inventory.value?.complete ||
    stale.value ||
    !!error.value
  )
    return;
  emit("scan", {
    platformFsSlug: props.platform.selection_key,
    relativePath: scope.value,
    folderInventory: {
      mappingId: mapping.value.id,
      runId: inventory.value.run_id,
      generation: inventory.value.generation,
    },
  });
}
</script>

<template>
  <div class="scan-folder-panel">
    <p v-if="conflictMessage" role="alert">
      {{ t(conflictMessage) }}
    </p>
    <p v-if="mappingError" role="alert">
      {{ t("scan.folder-panel-mapping-error") }}
    </p>
    <template v-if="mapping">
      <ScanFolderPicker
        :root-id="mapping.storage_root_id"
        :mapping-path="mapping.relative_path"
        :disabled="loading || !!pending"
        @select="scope = $event"
        @ready="pickerReady = $event"
      />
      <p>
        {{
          t("scan.folder-picker-selected", {
            path: scope || t("scan.folder-picker-root"),
          })
        }}
      </p>
      <ZATextField
        v-model="scope"
        :label="t('scan.folder-panel-scope')"
        :disabled="loading || !!pending"
      />
      <p>{{ t("scan.folder-panel-scope-help") }}</p>
      <p v-if="stale" role="alert">{{ t("scan.folder-review-stale") }}</p>
      <FolderStructureReview
        v-if="pickerReady"
        :inventory="inventory"
        :cases="cases"
        :platform="platform?.display_name || ''"
        :can-manage="true"
        :loading="loading"
        :error="error"
        :pending="!!pending"
        @load="refresh"
        @advance="review.advance"
        @next-page="review.nextPage"
        @choose="review.choose"
        @revoke="review.revoke"
        @resume="review.resume"
        @cancel="review.cancel"
      />
      <div v-if="inventory?.complete">
        <p>{{ t("scan.folder-panel-preview") }}</p>
        <ul>
          <li v-for="candidate in candidatePage" :key="candidate.relative_path">
            {{ candidate.relative_path }}
          </li>
        </ul>
        <p v-if="candidateNext">
          {{ t("scan.folder-panel-preview-partial") }}
        </p>
        <ZABtn
          :disabled="loading || !candidateHistory.length"
          @click="review.previousCandidates"
          >{{ t("scan.folder-panel-previous") }}</ZABtn
        >
        <ZABtn
          :disabled="loading || !candidateNext"
          @click="review.nextCandidates"
          >{{ t("scan.folder-panel-next") }}</ZABtn
        >
      </div>
      <ZABtn
        :disabled="
          disabled ||
          !pickerReady ||
          loading ||
          !!pending ||
          !inventory?.complete ||
          stale ||
          !!error
        "
        @click="scan"
        >{{ t("scan.folder-panel-scan") }}</ZABtn
      >
    </template>
  </div>
</template>

<style scoped>
.scan-folder-panel {
  min-width: 0;
  overflow-wrap: anywhere;
}
</style>
