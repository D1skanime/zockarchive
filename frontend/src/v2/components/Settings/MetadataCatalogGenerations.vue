<script setup lang="ts">
import { ZABtn, ZATextField } from "@v2/lib";
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { CatalogGenerationResponse } from "@/__generated__";
import { configApi } from "@/services/api/config";
import SettingsSection from "@/v2/components/Settings/SettingsSection.vue";

const { t } = useI18n();
const generations = ref<CatalogGenerationResponse[]>([]);
const busy = ref(false);
const activating = ref<number | null>(null);
const manifestFile = ref<File | null>(null);
const shardFiles = ref<File[]>([]);
const importing = ref(false);
const importState = ref("");
const importError = ref("");
const draftRomId = ref("");
const draftNamespace = ref("za.local");
const draftTitle = ref("");
const draftState = ref("");

interface CatalogImportJob {
  job_id: string;
  state: string;
  generation_id?: number | null;
  error?: string | null;
}

function setManifest(files: FileList | null) {
  manifestFile.value = files?.item(0) ?? null;
}

function setShards(files: FileList | null) {
  shardFiles.value = files ? Array.from(files) : [];
}

function selectManifest(event: Event) {
  setManifest((event.target as HTMLInputElement).files);
}

function selectShards(event: Event) {
  setShards((event.target as HTMLInputElement).files);
}

async function queueImport() {
  if (!manifestFile.value || shardFiles.value.length === 0) return;
  importing.value = true;
  try {
    const shards = Object.fromEntries(
      await Promise.all(
        shardFiles.value.map(async (file) => [file.name, await file.text()]),
      ),
    );
    const { data } = await configApi.post<CatalogImportJob>(
      "/metadata-catalog/packages",
      {
        manifest: await manifestFile.value.text(),
        shards,
        source_label: "Local operator package",
        trust_level: "local",
      },
    );
    importState.value = data.state;
    await pollImport(data.job_id);
  } finally {
    importing.value = false;
  }
}

async function pollImport(jobId: string) {
  const { data } = await configApi.get<CatalogImportJob>(
    `/metadata-catalog/packages/${jobId}`,
  );
  importState.value = data.state;
  importError.value = data.error ?? "";
  if (data.state === "queued" || data.state === "running") {
    window.setTimeout(() => void pollImport(jobId), 1000);
  } else if (data.state === "staged") {
    await loadGenerations();
  }
}

async function createDraft() {
  const romId = Number(draftRomId.value);
  if (!Number.isInteger(romId) || romId < 1 || !draftTitle.value) return;
  const { data } = await configApi.post<{ id: number }>(
    "/metadata-catalog/curation/drafts",
    {
      namespace: draftNamespace.value,
      rom_id: romId,
      source_label: "Local draft",
    },
  );
  await configApi.put(`/metadata-catalog/curation/drafts/${data.id}/fields`, {
    field: "title",
    locale: "",
    value: draftTitle.value,
    provenance: { source: "operator" },
    rights_confirmed: true,
  });
  draftState.value = String(data.id);
}

async function exportDraft() {
  if (!draftState.value) return;
  const { data } = await configApi.post<{
    manifest: string;
    shards: Record<string, string>;
  }>(
    `/metadata-catalog/curation/drafts/${draftState.value}/export`,
    undefined,
    { params: { release_id: `local-${Date.now()}`, release_sequence: 1 } },
  );
  const blob = new Blob([data.manifest], { type: "application/json" });
  const anchor = document.createElement("a");
  anchor.href = URL.createObjectURL(blob);
  anchor.download = "metadata-catalog-manifest.json";
  anchor.click();
  URL.revokeObjectURL(anchor.href);
}

async function loadGenerations() {
  busy.value = true;
  try {
    const { data } = await configApi.get<CatalogGenerationResponse[]>(
      "/metadata-catalog/generations",
    );
    generations.value = data;
  } finally {
    busy.value = false;
  }
}

async function activate(generation: CatalogGenerationResponse) {
  activating.value = generation.id;
  try {
    await configApi.post(
      `/metadata-catalog/generations/${generation.id}/activate`,
    );
    await loadGenerations();
  } finally {
    activating.value = null;
  }
}

onMounted(() => void loadGenerations());
</script>

<template>
  <SettingsSection
    :title="t('settings.metadata-catalogs')"
    icon="mdi-database-lock-outline"
  >
    <div class="d-flex flex-column ga-3 pa-4">
      <div class="d-flex flex-wrap align-end ga-3">
        <label>
          <span class="d-sr-only">{{ t("settings.metadata-catalogs") }}</span>
          <input
            accept="application/json"
            type="file"
            @change="selectManifest"
          />
        </label>
        <label>
          <span class="d-sr-only">{{ t("settings.metadata-catalogs") }}</span>
          <input
            accept="application/x-ndjson,application/json,.jsonl"
            multiple
            type="file"
            @change="selectShards"
          />
        </label>
        <ZABtn
          :disabled="!manifestFile || shardFiles.length === 0"
          :loading="importing"
          @click="queueImport"
        >
          {{ t("common.upload") }}
        </ZABtn>
        <span v-if="importState">{{ importState }}</span>
        <span v-if="importError">{{ importError }}</span>
      </div>
      <div class="d-flex flex-wrap align-end ga-3">
        <ZATextField v-model="draftNamespace" :label="t('common.name')" />
        <ZATextField
          v-model="draftRomId"
          inputmode="numeric"
          :label="t('common.name')"
        />
        <ZATextField v-model="draftTitle" :label="t('common.name')" />
        <ZABtn @click="createDraft">{{ t("common.create") }}</ZABtn>
        <ZABtn :disabled="!draftState" @click="exportDraft">
          {{ t("common.save") }}
        </ZABtn>
        <span v-if="draftState">{{ draftState }}</span>
      </div>
      <div
        v-for="generation in generations"
        :key="generation.id"
        class="d-flex flex-wrap align-center justify-space-between ga-3"
      >
        <div class="d-flex flex-column">
          <strong>{{ generation.state }}</strong>
          <span
            >{{ generation.entry_count }} ·
            {{ generation.manifest_digest }}</span
          >
          <span>{{ generation.namespace }}</span>
          <span>{{ generation.source_label }}</span>
          <span>{{ generation.trust_level }}</span>
        </div>
        <ZABtn
          v-if="generation.state !== 'active'"
          size="small"
          :loading="activating === generation.id"
          :disabled="busy"
          @click="activate(generation)"
        >
          {{ t("common.save") }}
        </ZABtn>
      </div>
      <p v-if="!busy && generations.length === 0" class="ma-0">
        {{ t("common.no-results") }}
      </p>
      <ZABtn
        size="small"
        variant="text"
        :loading="busy"
        @click="loadGenerations"
      >
        {{ t("common.refresh") }}
      </ZABtn>
    </div>
  </SettingsSection>
</template>
