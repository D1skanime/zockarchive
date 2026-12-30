<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { ref } from "vue";
import { configApi } from "@/services/api/config";
import CommunityWithdrawalPreview from "@/v2/components/Community/CommunityWithdrawalPreview.vue";
import MetadataCatalogPackageDownloads from "@/v2/components/Settings/MetadataCatalogPackageDownloads.vue";
import { useSnackbar } from "@/v2/composables/useSnackbar";

interface CommunityEvidence {
  evidence_key: string;
  catalog_id: string;
  provider_namespace: string;
  provider_id: string;
  original_title: string;
  state: string;
  withdrawn: boolean;
}

interface CatalogExport {
  manifest: string;
  shards: Record<string, string>;
}

const props = defineProps<{
  generationId: number;
  namespace: string;
  canCurate: boolean;
  active: boolean;
}>();
const snackbar = useSnackbar();
const evidence = ref<CommunityEvidence[]>([]);
const loading = ref(false);
const exporting = ref<string | null>(null);
const withdrawalPackage = ref<CatalogExport | null>(null);

function errorText(error: unknown) {
  return error instanceof Error ? error.message : String(error);
}

async function load() {
  loading.value = true;
  withdrawalPackage.value = null;
  try {
    evidence.value = (
      await configApi.get<CommunityEvidence[]>(
        `/metadata-catalog/generations/${props.generationId}/community-evidence`,
      )
    ).data;
  } catch (error) {
    snackbar.error(errorText(error));
  } finally {
    loading.value = false;
  }
}

async function exportWithdrawal(item: CommunityEvidence) {
  exporting.value = item.evidence_key;
  try {
    withdrawalPackage.value = (
      await configApi.post<CatalogExport>(
        `/metadata-catalog/generations/${props.generationId}/community-evidence/${item.evidence_key}/withdrawal/export`,
      )
    ).data;
    snackbar.success(
      "Local withdrawal package prepared. It is not imported or activated.",
    );
  } catch (error) {
    snackbar.error(errorText(error));
  } finally {
    exporting.value = null;
  }
}
</script>

<template>
  <div class="d-flex flex-column ga-2 pt-2">
    <ZABtn size="small" variant="text" :loading="loading" @click="load">
      Review community learning evidence
    </ZABtn>
    <p v-if="evidence.length" class="ma-0 text-medium-emphasis">
      Preparing a withdrawal only downloads a local delta package. Import and
      activation remain separate protected operator actions.
    </p>
    <article
      v-for="item in evidence"
      :key="item.evidence_key"
      class="d-flex flex-wrap align-center justify-space-between ga-2 pa-2 border rounded"
    >
      <span>
        {{ item.original_title }} · {{ item.provider_namespace }}:
        {{ item.provider_id }} · {{ item.state }}
      </span>
      <CommunityWithdrawalPreview
        v-if="canCurate && active && item.state === 'active'"
        :namespace="namespace"
        :generation-id="generationId"
        :evidence-key="item.evidence_key"
      />
      <ZABtn
        v-if="active && !item.withdrawn"
        size="small"
        color="warning"
        :loading="exporting === item.evidence_key"
        @click="exportWithdrawal(item)"
      >
        Prepare local withdrawal
      </ZABtn>
    </article>
    <MetadataCatalogPackageDownloads
      v-if="withdrawalPackage"
      :manifest="withdrawalPackage.manifest"
      :shards="withdrawalPackage.shards"
    />
  </div>
</template>
