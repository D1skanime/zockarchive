<script setup lang="ts">
// ScanSettings — v2-native editor for the scan.* section of config.yml
// (metadata/artwork priority, region & language priority, media types,
// gamelist/pegasus export). Persists via PUT /config/scan.
//
// Provider / region / language identifiers are proper nouns or codes, so
// they stay as data constants; only descriptive prose goes through i18n.
import { ZAAlert, ZABtn, ZASpinner } from "@v2/lib";
import { storeToRefs } from "pinia";
import { computed, onBeforeUnmount, onMounted, reactive, ref } from "vue";
import { useI18n } from "vue-i18n";
import { onBeforeRouteLeave } from "vue-router";
import type { MetadataMediaType, ScanSettingsPayload } from "@/__generated__";
import ScanSettingsForm from "@/v2/components/Settings/ScanSettingsForm.vue";
import type { ScanForm } from "@/v2/components/Settings/scanSettingsForm";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import configApi from "@/v2/data/adapters/legacy/services/api/config";
import storeAuth from "@/v2/data/adapters/legacy/stores/auth";
import storeConfig, {
  type Config,
} from "@/v2/data/adapters/legacy/stores/config";

const { t } = useI18n();
const confirm = useConfirm();
const configStore = storeConfig();
const { config } = storeToRefs(configStore);
const authStore = storeAuth();
const snackbar = useSnackbar();

function configToForm(cfg: Config): ScanForm {
  const overrides = cfg.SCAN_ARTWORK_PRIORITY_OVERRIDES ?? {};
  return {
    metadata: [...(cfg.SCAN_METADATA_PRIORITY ?? [])],
    artwork: [...(cfg.SCAN_ARTWORK_PRIORITY ?? [])],
    coverEnabled: "url_cover" in overrides,
    cover: [...(overrides.url_cover ?? cfg.SCAN_ARTWORK_PRIORITY ?? [])],
    screenshotEnabled: "url_screenshots" in overrides,
    screenshot: [
      ...(overrides.url_screenshots ?? cfg.SCAN_ARTWORK_PRIORITY ?? []),
    ],
    manualEnabled: "url_manual" in overrides,
    manual: [...(overrides.url_manual ?? cfg.SCAN_ARTWORK_PRIORITY ?? [])],
    region: [...(cfg.SCAN_REGION_PRIORITY ?? [])],
    language: [...(cfg.SCAN_LANGUAGE_PRIORITY ?? [])],
    media: [...(cfg.SCAN_MEDIA ?? [])],
    gamelistExport: cfg.GAMELIST_AUTO_EXPORT_ON_SCAN ?? false,
    gamelistThumbnail: (cfg.GAMELIST_MEDIA_THUMBNAIL ??
      "box2d") as MetadataMediaType,
    gamelistImage: (cfg.GAMELIST_MEDIA_IMAGE ??
      "screenshot") as MetadataMediaType,
    pegasusExport: cfg.PEGASUS_AUTO_EXPORT_ON_SCAN ?? false,
  };
}

function formToPayload(f: ScanForm): ScanSettingsPayload {
  return {
    metadata_priority: f.metadata,
    artwork_priority: f.artwork,
    cover_priority: f.coverEnabled ? f.cover : null,
    screenshot_priority: f.screenshotEnabled ? f.screenshot : null,
    manual_priority: f.manualEnabled ? f.manual : null,
    region_priority: f.region,
    language_priority: f.language,
    media: f.media as MetadataMediaType[],
    gamelist_export: f.gamelistExport,
    gamelist_thumbnail: f.gamelistThumbnail,
    gamelist_image: f.gamelistImage,
    pegasus_export: f.pegasusExport,
  };
}

const form = reactive<ScanForm>(configToForm(config.value));
// Snapshot of the last-saved payload, for dirty detection.
const savedSnapshot = ref(JSON.stringify(formToPayload(form)));

function resetForm(cfg: Config) {
  Object.assign(form, configToForm(cfg));
  savedSnapshot.value = JSON.stringify(formToPayload(form));
}

const dirty = computed(
  () => JSON.stringify(formToPayload(form)) !== savedSnapshot.value,
);

const canEdit = computed(
  () =>
    authStore.scopes.includes("platforms.write") &&
    config.value.CONFIG_FILE_WRITABLE,
);

const loading = ref(true);
const loadError = ref(false);
const saving = ref(false);

async function loadConfig() {
  loading.value = true;
  loadError.value = false;
  try {
    resetForm(await configStore.fetchConfig({ rethrow: true }));
  } catch {
    loadError.value = true;
  } finally {
    loading.value = false;
  }
}

onMounted(loadConfig);

function onReset() {
  resetForm(config.value);
}

async function onSave() {
  saving.value = true;
  try {
    const payload = formToPayload(form);
    await configApi.updateScanSettings(payload);
    savedSnapshot.value = JSON.stringify(payload);
    await configStore.fetchConfig();
    snackbar.success(t("settings.scan-settings-saved"));
  } catch (err) {
    const e = err as {
      response?: { data?: { detail?: string }; statusText?: string };
      message?: string;
    };
    const detail =
      e?.response?.data?.detail || e?.response?.statusText || e?.message;
    snackbar.error(t("settings.scan-settings-save-error", { detail }));
  } finally {
    saving.value = false;
  }
}

// ── Unsaved-changes guard ───────────────────────────────────────────
// Block navigating away with pending edits until the user saves,
// discards, or explicitly confirms leaving. Two layers: an in-app route
// guard for SPA navigation, and `beforeunload` for tab close / reload /
// external links.
const hasPendingEdits = () => dirty.value && canEdit.value;

onBeforeRouteLeave(async () => {
  if (!hasPendingEdits()) return true;
  return confirm({
    title: t("settings.scan-leave-title"),
    body: t("settings.scan-leave-body"),
    confirmText: t("settings.scan-leave-confirm"),
    tone: "warning",
  });
});

function onBeforeUnload(e: BeforeUnloadEvent) {
  if (!hasPendingEdits()) return;
  e.preventDefault();
  // Legacy browsers require returnValue to be set to trigger the prompt.
  e.returnValue = "";
}

onMounted(() => window.addEventListener("beforeunload", onBeforeUnload));
onBeforeUnmount(() =>
  window.removeEventListener("beforeunload", onBeforeUnload),
);
</script>

<template>
  <div v-if="loading" class="r-v2-scan-settings__loading">
    <ZASpinner />
  </div>
  <div v-else-if="loadError" class="r-v2-section-stack r-v2-scan-settings">
    <ZAAlert type="error">
      <template #title>
        {{ t("settings.scan-settings-load-error-title") }}
      </template>
      {{ t("settings.scan-settings-load-error-desc") }}
      <template #actions>
        <ZABtn variant="text" :loading="loading" @click="loadConfig">
          {{ t("common.try-again") }}
        </ZABtn>
      </template>
    </ZAAlert>
  </div>
  <div v-else class="r-v2-section-stack r-v2-scan-settings">
    <ZAAlert v-if="!config.CONFIG_FILE_MOUNTED" type="error">
      <template #title>
        {{ t("settings.config-file-not-mounted-title") }}
      </template>
      {{ t("settings.config-file-not-mounted-desc") }}
    </ZAAlert>
    <ZAAlert
      v-if="config.CONFIG_FILE_MOUNTED && config.CONFIG_FILE_PARSE_ERROR"
      type="error"
    >
      <template #title>
        {{ t("settings.config-file-parse-error-title") }}
      </template>
      {{
        t("settings.config-file-parse-error-desc", {
          error: config.CONFIG_FILE_PARSE_ERROR,
        })
      }}
    </ZAAlert>
    <ZAAlert
      v-if="config.CONFIG_FILE_MOUNTED && !config.CONFIG_FILE_WRITABLE"
      type="warning"
    >
      <template #title>
        {{ t("settings.config-file-not-writable-title") }}
      </template>
      {{ t("settings.config-file-not-writable-desc") }}
    </ZAAlert>

    <ScanSettingsForm :form="form" :can-edit="canEdit" />

    <!-- Sticky save bar — appears once the form diverges from the saved
         config. Hidden entirely when the user can't edit. -->
    <Transition name="r-v2-scan-settings__bar">
      <div v-if="dirty && canEdit" class="r-v2-scan-settings__bar">
        <span class="r-v2-scan-settings__bar-label">
          {{ t("settings.scan-unsaved-changes") }}
        </span>
        <div class="r-v2-scan-settings__bar-actions">
          <ZABtn variant="text" :disabled="saving" @click="onReset">
            {{ t("common.discard") }}
          </ZABtn>
          <ZABtn
            variant="flat"
            color="primary"
            prepend-icon="mdi-content-save-outline"
            :loading="saving"
            @click="onSave"
          >
            {{ t("common.save") }}
          </ZABtn>
        </div>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.r-v2-scan-settings__loading {
  display: grid;
  place-items: center;
  min-height: 240px;
}

/* Extra bottom padding so the sticky save bar never covers the last
   section's controls. */
.r-v2-scan-settings {
  padding-bottom: 72px;
}

/* Sticky save bar pinned to the bottom of the content column. */
.r-v2-scan-settings__bar {
  position: sticky;
  bottom: 16px;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-top: 8px;
  padding: 12px 16px;
  border-radius: 12px;
  background: var(--r-color-panel);
  border: 1px solid var(--r-color-panel-border);
  box-shadow: 0 12px 32px color-mix(in srgb, black 32%, transparent);
}
.r-v2-scan-settings__bar-label {
  font-size: 13px;
  font-weight: var(--r-font-weight-medium);
  color: var(--r-color-fg-secondary);
}
.r-v2-scan-settings__bar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Keep this single save bar and the final setting above the app shell's
   narrow-screen navigation and the device safe area. */
html[data-bp~="sm-and-down"] .r-v2-scan-settings {
  padding-bottom: calc(
    72px + var(--r-bottom-nav-h) + env(safe-area-inset-bottom) +
      var(--r-space-2)
  );
}
html[data-bp~="sm-and-down"] .r-v2-scan-settings__bar {
  bottom: calc(
    var(--r-bottom-nav-h) + env(safe-area-inset-bottom) + var(--r-space-2)
  );
}

.r-v2-scan-settings__bar-enter-active,
.r-v2-scan-settings__bar-leave-active {
  transition:
    opacity var(--r-motion-med) var(--r-motion-ease-out),
    transform var(--r-motion-med) var(--r-motion-ease-out);
}
.r-v2-scan-settings__bar-enter-from,
.r-v2-scan-settings__bar-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
@media (prefers-reduced-motion: reduce) {
  .r-v2-scan-settings__bar-enter-from,
  .r-v2-scan-settings__bar-leave-to {
    transform: none;
  }
}
</style>
