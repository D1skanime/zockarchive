<script setup lang="ts">
import {
  ZAAlert,
  ZABtn,
  ZACard,
  ZADivider,
  ZAEmptyState,
  ZAList,
  ZAListItem,
  ZASkeletonBlock,
  ZASteps,
} from "@v2/lib";
import { usePlatformStorageMapping } from "./usePlatformStorageMapping";

const {
  t,
  canAdmin,
  roots,
  mapping,
  preview,
  stalePreview,
  entries,
  loading,
  browsing,
  saving,
  testing,
  refreshingPreview,
  removing,
  errorState,
  editing,
  step,
  currentPath,
  draft,
  platform,
  selectedRoot,
  tested,
  breadcrumbs,
  previewLabel,
  reload,
  browse,
  beginEdit,
  chooseRoot,
  selectCurrentFolder,
  testDraft,
  saveDraft,
  refreshPreview,
  removeCurrentMapping,
  cancelEdit,
  goBack,
} = usePlatformStorageMapping();
</script>

<template>
  <main class="r-storage" :aria-busy="loading">
    <header class="r-storage__head">
      <div>
        <p class="r-storage__eyebrow">
          {{ t("storage.administration", "Storage administration") }}
        </p>
        <h1>
          {{
            platform?.display_name ?? t("storage.platform", "Platform storage")
          }}
        </h1>
        <p>
          {{
            t(
              "storage.heading-hint",
              "Map a safe, read-only storage folder for this platform.",
            )
          }}
        </p>
      </div>
      <ZABtn variant="text" prepend-icon="mdi-arrow-left" @click="goBack">{{
        t("common.back", "Back")
      }}</ZABtn>
    </header>

    <ZAAlert v-if="!canAdmin || errorState === 'forbidden'" type="error">
      <template #title>{{
        t("storage.forbidden-title", "Administrator access required")
      }}</template>
      {{
        t(
          "storage.forbidden",
          "Storage administration requires administrator access.",
        )
      }}
    </ZAAlert>
    <template v-else-if="loading">
      <ZASkeletonBlock height="132" />
      <ZASkeletonBlock height="260" class="r-storage__skeleton" />
    </template>
    <ZAAlert v-else-if="errorState === 'unreachable'" type="error">
      <template #title>{{
        t("storage.unreachable-title", "Storage root is unavailable")
      }}</template>
      {{
        t(
          "storage.unreachable",
          "The storage root could not be reached. Existing mappings remain unchanged.",
        )
      }}
      <template #append
        ><ZABtn variant="outlined" @click="reload">{{
          t("storage.check-again", "Check again")
        }}</ZABtn></template
      >
    </ZAAlert>
    <ZAAlert v-else-if="errorState === 'generic'" type="error">
      <template #title>{{
        t("common.error", "Something went wrong")
      }}</template>
      {{
        t(
          "storage.reload-hint",
          "Reload the mapping and review it before continuing.",
        )
      }}
      <template #append
        ><ZABtn variant="outlined" @click="reload">{{
          t("common.reload", "Reload")
        }}</ZABtn></template
      >
    </ZAAlert>

    <template v-else>
      <ZACard class="r-storage__summary">
        <div class="r-storage__summary-title">
          <div>
            <p class="r-storage__label">
              {{ t("storage.active-mapping", "Active mapping") }}
            </p>
            <h2 v-if="mapping">
              {{
                roots.find((root) => root.id === mapping!.storage_root_id)
                  ?.name ?? t("storage.root", "Storage root")
              }}
            </h2>
            <h2 v-else>
              {{ t("storage.unmapped", "No storage folder mapped") }}
            </h2>
            <p v-if="mapping" class="r-storage__path">
              {{
                mapping.relative_path || t("storage.root-folder", "Root folder")
              }}
            </p>
          </div>
          <ZABtn
            variant="flat"
            color="primary"
            :disabled="roots.length === 0"
            @click="beginEdit"
            >{{
              mapping
                ? t("storage.change", "Change mapping")
                : t("storage.map", "Map storage")
            }}</ZABtn
          >
        </div>
        <ZADivider class="r-storage__divider" />
        <div class="r-storage__preview">
          <p class="r-storage__label">{{ t("storage.preview", "Preview") }}</p>
          <p aria-live="polite">{{ previewLabel }}</p>
          <p
            v-if="preview?.state === 'pending' && stalePreview"
            class="r-storage__muted"
          >
            {{
              t(
                "storage.preview-old",
                "The previous preview remains visible while a new one is running.",
              )
            }}
          </p>
          <ZABtn
            v-if="mapping"
            variant="text"
            :loading="refreshingPreview"
            @click="refreshPreview"
            >{{ t("storage.refresh-preview", "Refresh preview") }}</ZABtn
          >
        </div>
        <div v-if="mapping" class="r-storage__danger">
          <ZABtn
            variant="text"
            color="danger"
            :loading="removing"
            @click="removeCurrentMapping"
            >{{ t("storage.remove", "Remove mapping") }}</ZABtn
          >
          <span>{{
            t("storage.files-unchanged", "Original files remain unchanged.")
          }}</span>
        </div>
      </ZACard>

      <ZACard v-if="editing" class="r-storage__workspace">
        <ZASteps
          :current="step"
          :steps="[
            { label: t('storage.root', 'Root') },
            { label: t('storage.folder', 'Folder') },
            { label: t('storage.test', 'Test') },
            { label: t('common.save', 'Save') },
          ]"
        />
        <section v-if="step === 1" class="r-storage__section">
          <h2>{{ t("storage.choose-root", "Choose a storage root") }}</h2>
          <ZAList>
            <ZAListItem
              v-for="root in roots"
              :key="root.id"
              :title="root.name"
              :subtitle="
                root.active
                  ? t('storage.root-active', 'Active')
                  : t('storage.root-inactive', 'Inactive')
              "
              :prepend-icon="
                root.health.reachable
                  ? 'mdi-folder-outline'
                  : 'mdi-folder-alert-outline'
              "
              :disabled="!root.active || !root.health.reachable"
              append-icon="mdi-chevron-right"
              @click="chooseRoot(root.id)"
            />
          </ZAList>
        </section>
        <section v-else-if="step === 2" class="r-storage__section">
          <div class="r-storage__section-head">
            <div>
              <h2>{{ t("storage.choose-folder", "Choose a folder") }}</h2>
              <p>
                {{ selectedRoot?.name
                }}<span v-for="crumb in breadcrumbs" :key="crumb">
                  / {{ crumb }}</span
                >
              </p>
            </div>
            <ZABtn variant="outlined" @click="selectCurrentFolder">{{
              t("storage.select-folder", "Select this folder")
            }}</ZABtn>
          </div>
          <ZAAlert type="info">{{
            t(
              "storage.recursive-scope",
              "The selected folder and all of its descendants are included. Sibling folders are excluded.",
            )
          }}</ZAAlert>
          <ZASkeletonBlock v-if="browsing" height="180" />
          <ZAEmptyState
            v-else-if="entries.length === 0"
            icon="mdi-folder-open-outline"
            :title="t('storage.empty-folder', 'No child folders here')"
            :description="
              t(
                'storage.empty-folder-hint',
                'This open folder can still be selected.',
              )
            "
          />
          <ZAList v-else>
            <ZAListItem
              v-for="entry in entries"
              :key="entry.relative_path"
              :title="entry.name"
              :prepend-icon="
                entry.navigable
                  ? 'mdi-folder-outline'
                  : 'mdi-folder-lock-outline'
              "
              :append-icon="entry.navigable ? 'mdi-chevron-right' : undefined"
              :disabled="!entry.navigable"
              @click="browse(entry.relative_path)"
            />
          </ZAList>
          <div class="r-storage__actions">
            <ZABtn
              variant="text"
              :disabled="!currentPath"
              @click="browse(currentPath.split('/').slice(0, -1).join('/'))"
              >{{ t("storage.up", "Up one folder") }}</ZABtn
            >
            <ZABtn variant="text" @click="step = 1">{{
              t("storage.change-root", "Choose another root")
            }}</ZABtn>
          </div>
        </section>
        <section v-else class="r-storage__section">
          <h2>{{ t("storage.review", "Review and test") }}</h2>
          <p>
            {{ selectedRoot?.name }} /
            {{ draft.relativePath || t("storage.root-folder", "Root folder") }}
          </p>
          <ZAAlert type="info">{{
            t(
              "storage.review-hint",
              "Run the safety test before saving. Changing the root or folder requires a new test.",
            )
          }}</ZAAlert>
          <div class="r-storage__actions">
            <ZABtn variant="outlined" :loading="testing" @click="testDraft">{{
              t("storage.test", "Run safety test")
            }}</ZABtn>
            <ZABtn
              variant="flat"
              color="primary"
              :disabled="!tested"
              :loading="saving"
              @click="saveDraft"
              >{{ t("common.save", "Save mapping") }}</ZABtn
            >
          </div>
        </section>
        <div class="r-storage__footer">
          <ZABtn variant="text" @click="cancelEdit">{{
            t("common.cancel", "Cancel")
          }}</ZABtn>
        </div>
      </ZACard>
    </template>
  </main>
</template>

<style scoped>
.r-storage {
  max-width: 1040px;
  margin: 0 auto;
  padding: 32px var(--r-row-pad) 72px;
  display: grid;
  gap: 20px;
}
.r-storage__head,
.r-storage__summary-title,
.r-storage__section-head,
.r-storage__actions,
.r-storage__danger {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--r-space-3);
}
.r-storage__head {
  align-items: flex-start;
}
.r-storage__head h1,
.r-storage h2,
.r-storage p {
  margin: 0;
}
.r-storage__head h1 {
  font-size: var(--r-font-size-2xl);
}
.r-storage__head p,
.r-storage__muted,
.r-storage__path,
.r-storage__danger {
  color: var(--r-color-fg-muted);
}
.r-storage__eyebrow,
.r-storage__label {
  font-size: var(--r-font-size-xs);
  font-weight: var(--r-font-weight-bold);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--r-color-fg-muted);
}
.r-storage__summary,
.r-storage__workspace {
  padding: 24px;
}
.r-storage__divider {
  margin: 20px 0;
}
.r-storage__preview,
.r-storage__section {
  display: grid;
  gap: 12px;
}
.r-storage__danger {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--r-color-border);
  justify-content: flex-start;
}
.r-storage__workspace {
  display: grid;
  gap: 24px;
}
.r-storage__footer {
  display: flex;
  justify-content: flex-end;
}
.r-storage__skeleton {
  margin-top: 20px;
}
html[data-bp~="xs"] .r-storage {
  padding-top: 20px;
}
html[data-bp~="xs"] .r-storage__head,
html[data-bp~="xs"] .r-storage__summary-title,
html[data-bp~="xs"] .r-storage__section-head {
  align-items: stretch;
  flex-direction: column;
}
</style>
