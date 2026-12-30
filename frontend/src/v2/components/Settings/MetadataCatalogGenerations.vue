<script setup lang="ts">
import { ZABtn, ZASwitch, ZATextField } from "@v2/lib";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type {
  CatalogCurationStatusResponse,
  CatalogImportJobResponse,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import HiddenGamesPicker from "@/v2/components/Settings/HiddenGamesPicker.vue";
import MetadataCatalogDraftDescriptionEditor from "@/v2/components/Settings/MetadataCatalogDraftDescriptionEditor.vue";
import MetadataCatalogDraftProposals from "@/v2/components/Settings/MetadataCatalogDraftProposals.vue";
import MetadataCatalogGenerationList from "@/v2/components/Settings/MetadataCatalogGenerationList.vue";
import MetadataCatalogPackageDownloads from "@/v2/components/Settings/MetadataCatalogPackageDownloads.vue";
import SettingsSection from "@/v2/components/Settings/SettingsSection.vue";
import { useSnackbar } from "@/v2/composables/useSnackbar";

interface CatalogDraftField {
  field: string;
  locale: string;
  value: string;
  rights_confirmed: boolean;
  public_context_confirmed: boolean;
  review_status: string;
  revision: number;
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
const generationRefreshKey = ref(0);
const manifestFile = ref<File | null>(null);
const shardFiles = ref<File[]>([]);
const importing = ref(false);
const officialPackage = ref(false);
const signature = ref("");
const importState = ref("");
const importError = ref("");
const curationEnabled = ref(false);
const canCurate = ref(false);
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
  return (
    field.rights_confirmed &&
    portableDraftFields.has(field.field) &&
    (field.field !== "learning_evidence" ||
      (field.public_context_confirmed && field.review_status === "approved"))
  );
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
    const { data } = await configApi.post<CatalogImportJobResponse>(
      "/metadata-catalog/packages",
      {
        manifest: await manifestFile.value.text(),
        shards,
        source_label: officialPackage.value
          ? "Publisher-signed package"
          : "Local operator package",
        trust_level: officialPackage.value ? "official" : "local",
        signature: officialPackage.value ? signature.value.trim() : undefined,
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
    const { data } = await configApi.get<CatalogImportJobResponse>(
      `/metadata-catalog/packages/${jobId}`,
    );
    importState.value = data.state;
    importError.value = data.error ?? "";
    if (data.state === "queued" || data.state === "running")
      pollTimer = window.setTimeout(() => void pollImport(jobId), 1000);
    else if (data.state === "staged") generationRefreshKey.value += 1;
    else if (importError.value) snackbar.error(importError.value);
  } catch (error) {
    importError.value = errorText(error);
    snackbar.error(importError.value);
  }
}

async function loadCurationStatus() {
  try {
    const status = (
      await configApi.get<CatalogCurationStatusResponse>(
        "/metadata-catalog/curation/status",
      )
    ).data;
    curationEnabled.value = status.enabled;
    canCurate.value = status.can_curate;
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
          expected_revision:
            draft.value.fields.find((field) => field.field === "title")
              ?.revision ?? 0,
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
          expected_revision:
            draft.value.fields.find(
              (field) =>
                field.field === "description" && field.locale === locale,
            )?.revision ?? 0,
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
watch(targetRomIds, resetDraftForm);
onMounted(() => {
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
          <ZASwitch
            v-model="officialPackage"
            :label="t('settings.metadata-catalog-official-package')"
          />
          <ZATextField
            v-if="officialPackage"
            v-model="signature"
            :label="t('settings.metadata-catalog-package-signature')"
            autocomplete="off"
          />
          <ZABtn
            :disabled="
              !manifestFile ||
              shardFiles.length === 0 ||
              (officialPackage && !signature.trim())
            "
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
        v-if="curationEnabled && canCurate"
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
            :fields="draft.fields"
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
      <p v-else-if="curationEnabled" class="ma-0 text-medium-emphasis">
        {{ t("settings.metadata-catalog-curation-restricted") }}
      </p>
      <p v-else class="ma-0 text-medium-emphasis">
        Local catalog curation is disabled for this installation.
      </p>
      <MetadataCatalogGenerationList
        :refresh-key="generationRefreshKey"
        :can-curate="curationEnabled && canCurate"
      />
    </div>
  </SettingsSection>
</template>
