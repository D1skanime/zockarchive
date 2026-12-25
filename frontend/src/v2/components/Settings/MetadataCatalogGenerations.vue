<script setup lang="ts">
import { ZABtn, ZASwitch, ZATextField } from "@v2/lib";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { CatalogGenerationResponse } from "@/__generated__";
import { configApi } from "@/services/api/config";
import HiddenGamesPicker from "@/v2/components/Settings/HiddenGamesPicker.vue";
import MetadataCatalogCommunityWithdrawals from "@/v2/components/Settings/MetadataCatalogCommunityWithdrawals.vue";
import MetadataCatalogDraftDescriptionEditor from "@/v2/components/Settings/MetadataCatalogDraftDescriptionEditor.vue";
import MetadataCatalogDraftProposals from "@/v2/components/Settings/MetadataCatalogDraftProposals.vue";
import MetadataCatalogPackageDownloads from "@/v2/components/Settings/MetadataCatalogPackageDownloads.vue";
import SettingsSection from "@/v2/components/Settings/SettingsSection.vue";
import { useSnackbar } from "@/v2/composables/useSnackbar";

interface CatalogImportJob {
  job_id: string;
  state: string;
  error?: string | null;
}
interface CatalogDraftField {
  field: string;
  locale: string;
  value: string;
  rights_confirmed: boolean;
}
interface CatalogDraft {
  id: number;
  catalog_id: string;
  exportable_fields: number;
  fields: CatalogDraftField[];
}
interface CatalogExport {
  manifest: string;
  shards: Record<string, string>;
}

const { t } = useI18n();
const snackbar = useSnackbar();
const generations = ref<CatalogGenerationResponse[]>([]);
const busy = ref(false);
const activating = ref<number | null>(null);
const manifestFile = ref<File | null>(null);
const shardFiles = ref<File[]>([]);
const importing = ref(false);
const importState = ref("");
const importError = ref("");
const curationEnabled = ref(false);
const targetRomIds = ref<number[]>([]);
const draftNamespace = ref("za.local");
const draftTitle = ref("");
const draftProvenance = ref("");
const rightsConfirmed = ref(false);
const draft = ref<CatalogDraft | null>(null);
const draftError = ref("");
const exportPackage = ref<CatalogExport | null>(null);
let pollTimer: number | undefined;

const hasReviewedTitle = computed(() =>
  (draft.value?.fields ?? []).some(
    (field) => field.field === "title" && field.rights_confirmed,
  ),
);
const portableDraftFields = new Set([
  "aliases",
  "description",
  "identifiers",
  "kind",
  "learning_evidence",
  "platform_key",
  "title",
]);

function isExportableDraftField(field: CatalogDraftField) {
  return field.rights_confirmed && portableDraftFields.has(field.field);
}

function errorText(error: unknown) {
  return error instanceof Error ? error.message : String(error);
}
function setManifest(files: FileList | null) {
  manifestFile.value = files?.item(0) ?? null;
}
function setShards(files: FileList | null) {
  shardFiles.value = files ? Array.from(files) : [];
}

function resetDraftForm() {
  draft.value = null;
  draftTitle.value = "";
  draftProvenance.value = "";
  rightsConfirmed.value = false;
  draftError.value = "";
  exportPackage.value = null;
}

async function queueImport() {
  if (!manifestFile.value || shardFiles.value.length === 0) return;
  importing.value = true;
  importError.value = "";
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
  } catch (error) {
    importError.value = errorText(error);
    snackbar.error(importError.value);
  } finally {
    importing.value = false;
  }
}

async function pollImport(jobId: string) {
  try {
    const { data } = await configApi.get<CatalogImportJob>(
      `/metadata-catalog/packages/${jobId}`,
    );
    importState.value = data.state;
    importError.value = data.error ?? "";
    if (data.state === "queued" || data.state === "running")
      pollTimer = window.setTimeout(() => void pollImport(jobId), 1000);
    else if (data.state === "staged") await loadGenerations();
    else if (importError.value) snackbar.error(importError.value);
  } catch (error) {
    importError.value = errorText(error);
    snackbar.error(importError.value);
  }
}

async function loadCurationStatus() {
  try {
    curationEnabled.value = (
      await configApi.get<{ enabled: boolean }>(
        "/metadata-catalog/curation/status",
      )
    ).data.enabled;
  } catch (error) {
    curationEnabled.value = false;
    console.error(error);
  }
}

async function createDraft() {
  const romId = targetRomIds.value[0];
  if (!romId) {
    draftError.value = "Choose one library game before creating a draft.";
    return;
  }
  resetDraftForm();
  try {
    draft.value = (
      await configApi.post<CatalogDraft>("/metadata-catalog/curation/drafts", {
        namespace: draftNamespace.value,
        rom_id: romId,
        source_label: "Local draft",
      })
    ).data;
    draftError.value = "";
    snackbar.success("Catalog draft created.");
  } catch (error) {
    draftError.value = errorText(error);
    snackbar.error(draftError.value);
  }
}

function updateDraft(nextDraft: CatalogDraft) {
  draft.value = nextDraft;
  exportPackage.value = null;
}

async function saveDraftField() {
  if (
    !draft.value ||
    !draftTitle.value.trim() ||
    !draftProvenance.value.trim()
  ) {
    draftError.value =
      "Title and provenance are required before saving a field.";
    return;
  }
  try {
    draft.value = (
      await configApi.put<CatalogDraft>(
        `/metadata-catalog/curation/drafts/${draft.value.id}/fields`,
        {
          field: "title",
          locale: "",
          value: draftTitle.value.trim(),
          provenance: { source: draftProvenance.value.trim() },
          rights_confirmed: rightsConfirmed.value,
        },
      )
    ).data;
    draftError.value = "";
    snackbar.success("Draft field saved.");
  } catch (error) {
    draftError.value = errorText(error);
    snackbar.error(draftError.value);
  }
}

async function saveDraftDescription(locale: string, value: string) {
  if (!draft.value || !draftProvenance.value.trim()) {
    draftError.value =
      "Rights and provenance are required before saving a field.";
    return;
  }
  try {
    draft.value = (
      await configApi.put<CatalogDraft>(
        `/metadata-catalog/curation/drafts/${draft.value.id}/fields`,
        {
          field: "description",
          locale,
          value,
          provenance: { source: draftProvenance.value.trim() },
          rights_confirmed: rightsConfirmed.value,
        },
      )
    ).data;
    draftError.value = "";
  } catch (error) {
    draftError.value = errorText(error);
    snackbar.error(draftError.value);
  }
}

function draftDescriptions() {
  return Object.fromEntries(
    (draft.value?.fields ?? [])
      .filter((field) => field.field === "description")
      .map((field) => [field.locale, field.value]),
  );
}

async function exportDraft() {
  if (!draft.value) return;
  try {
    const { data } = await configApi.post<CatalogExport>(
      `/metadata-catalog/curation/drafts/${draft.value.id}/export`,
      undefined,
      { params: { release_id: `local-${Date.now()}`, release_sequence: 1 } },
    );
    exportPackage.value = data;
  } catch (error) {
    draftError.value = errorText(error);
    snackbar.error(draftError.value);
  }
}
async function loadGenerations() {
  busy.value = true;
  try {
    generations.value = (
      await configApi.get<CatalogGenerationResponse[]>(
        "/metadata-catalog/generations",
      )
    ).data;
  } finally {
    busy.value = false;
  }
}
async function activate(generation: CatalogGenerationResponse) {
  activating.value = generation.id;
  try {
    await configApi.post(
      `/metadata-catalog/generations/${generation.id}/${
        generation.state === "retired" ? "rollback" : "activate"
      }`,
    );
    await loadGenerations();
    snackbar.success("Catalog generation activated.");
  } catch (error) {
    snackbar.error(errorText(error));
  } finally {
    activating.value = null;
  }
}
watch(targetRomIds, resetDraftForm);
onMounted(() => {
  void loadGenerations();
  void loadCurationStatus();
});
onBeforeUnmount(() => window.clearTimeout(pollTimer));
</script>

<template>
  <SettingsSection
    :title="t('settings.metadata-catalog-operator')"
    icon="mdi-database-lock-outline"
  >
    <div class="d-flex flex-column ga-4 pa-4">
      <p class="ma-0 text-medium-emphasis">
        {{ t("settings.metadata-catalog-portable-boundary") }}
      </p>
      <p class="ma-0 text-medium-emphasis">
        {{ t("settings.metadata-catalog-publication-boundary") }}
      </p>
      <section
        class="d-flex flex-column ga-2"
        aria-labelledby="catalog-import-title"
      >
        <h3 id="catalog-import-title" class="text-subtitle-1">
          Import package
        </h3>
        <p class="ma-0 text-medium-emphasis">
          Select one manifest JSON and every named JSONL shard it references.
        </p>
        <div class="d-flex flex-wrap align-end ga-3">
          <label
            ><span>Manifest JSON</span
            ><input
              accept="application/json"
              type="file"
              @change="setManifest(($event.target as HTMLInputElement).files)"
          /></label>
          <label
            ><span>Catalog JSONL data files</span
            ><input
              accept="application/x-ndjson,application/json,.jsonl"
              multiple
              type="file"
              @change="setShards(($event.target as HTMLInputElement).files)"
          /></label>
          <ZABtn
            :disabled="!manifestFile || shardFiles.length === 0"
            :loading="importing"
            @click="queueImport"
            >{{ t("common.upload") }}</ZABtn
          >
        </div>
        <p v-if="importState" class="ma-0" aria-live="polite">
          {{ importState }}
        </p>
        <p class="ma-0 text-medium-emphasis">
          {{ t("settings.metadata-catalog-import-status") }}
        </p>
        <p v-if="importError" class="ma-0 text-error" role="alert">
          {{ importError }}
        </p>
      </section>
      <section
        v-if="curationEnabled"
        class="d-flex flex-column ga-3"
        aria-labelledby="catalog-curation-title"
      >
        <h3 id="catalog-curation-title" class="text-subtitle-1">
          Create a local catalog draft
        </h3>
        <p class="ma-0 text-medium-emphasis">
          Select one existing library game. A draft remains private until its
          field rights are confirmed and exported.
        </p>
        <HiddenGamesPicker v-model="targetRomIds" /><ZATextField
          v-model="draftNamespace"
          label="Catalog namespace"
        />
        <ZABtn :disabled="targetRomIds.length !== 1" @click="createDraft"
          >Create draft</ZABtn
        >
        <template v-if="draft">
          <p class="ma-0">Catalog identity: {{ draft.catalog_id }}</p>
          <ZATextField v-model="draftTitle" :label="t('common.name')" />
          <ZATextField
            v-model="draftProvenance"
            label="Rights and provenance"
          />
          <ZASwitch
            v-model="rightsConfirmed"
            label="I confirm this field may be published"
          /><ZABtn @click="saveDraftField">Save reviewed field</ZABtn>
          <MetadataCatalogDraftDescriptionEditor
            :draft-id="draft.id"
            :descriptions="draftDescriptions()"
            @save="saveDraftDescription"
          />
          <MetadataCatalogDraftProposals
            :draft-id="draft.id"
            @saved="updateDraft"
          />
          <p v-if="draft.fields.length" class="ma-0 text-medium-emphasis">
            {{ draft.exportable_fields }} of {{ draft.fields.length }} reviewed
            fields are exportable.
          </p>
          <ul v-if="draft.fields.length" class="ma-0">
            <li
              v-for="field in draft.fields"
              :key="`${field.field}:${field.locale}`"
            >
              {{ field.field }} ({{ field.locale || "default" }}):
              {{
                isExportableDraftField(field)
                  ? "included"
                  : "excluded until rights are confirmed"
              }}
            </li>
          </ul>
          <ZABtn :disabled="!hasReviewedTitle" @click="exportDraft"
            >Export local package</ZABtn
          >
          <MetadataCatalogPackageDownloads
            v-if="exportPackage"
            :manifest="exportPackage.manifest"
            :shards="exportPackage.shards"
          />
        </template>
        <p v-if="draftError" class="ma-0 text-error" role="alert">
          {{ draftError }}
        </p>
      </section>
      <p v-else class="ma-0 text-medium-emphasis">
        Local catalog curation is disabled for this installation.
      </p>
      <section
        class="d-flex flex-column ga-3"
        aria-labelledby="catalog-generations-title"
      >
        <h3 id="catalog-generations-title" class="text-subtitle-1">
          Staged catalog generations
        </h3>
        <p class="ma-0 text-medium-emphasis">
          {{ t("settings.metadata-catalog-personal-precedence") }}
        </p>
        <div
          v-for="generation in generations"
          :key="generation.id"
          class="d-flex flex-wrap align-center justify-space-between ga-3"
        >
          <div class="d-flex flex-column">
            <strong>{{ generation.state }}</strong
            ><span
              >{{ generation.entry_count }} ·
              {{ generation.manifest_digest }}</span
            ><span
              >{{ generation.namespace }} · {{ generation.source_label }} ·
              {{ generation.trust_level }}</span
            >
          </div>
          <ZABtn
            v-if="generation.state !== 'active'"
            size="small"
            :loading="activating === generation.id"
            :disabled="busy"
            @click="activate(generation)"
            >{{
              generation.state === "retired" ? "Rollback" : "Activate"
            }}</ZABtn
          >
          <MetadataCatalogCommunityWithdrawals
            :generation-id="generation.id"
            :active="generation.state === 'active'"
          />
        </div>
        <p v-if="!busy && generations.length === 0" class="ma-0">
          {{ t("common.no-results") }}
        </p>
        <ZABtn
          size="small"
          variant="text"
          :loading="busy"
          @click="loadGenerations"
          >{{ t("common.refresh") }}</ZABtn
        >
      </section>
    </div>
  </SettingsSection>
</template>
