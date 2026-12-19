<script setup lang="ts">
// FilesTab browses the individual files that make up
// a (potentially multi-file) ROM.
//
// Layout mirrors ScreenshotsSubtab / SaveDataTab / MediaTab: a vertical
// subtab list on the left and a read/download content column on the right.
//
// Grouping is **folder-based**: every direct subfolder of the ROM
// becomes its own subtab, plus a "Root" subtab for files sitting
// directly under the ROM path. Folder names matching a known
// `RomFileCategory` (manual, soundtrack, dlc, update, …) inherit the
// category icon + label so detected folders read consistently;
// everything else falls back to a generic folder icon and the raw
// folder name. Per-file `category` metadata is still shown as a chip
// inside each row.
//
// Content column:
//   * ROM-info card (size, revision, ROM-level hashes — click to copy)
//   * Selection toolbar (select-all + per-selection Download / Copy-link
//     — also the path for "download everything in this subtab": select
//     all then act).
//   * One row per file with checkbox, relative path, category chip,
//     size, per-file hashes (click to copy), and per-row Download +
//     Copy-link buttons.
import { ZABtn, ZACheckbox, ZAEmptyState, ZAIcon } from "@v2/lib";
import { ref, toRef } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type { DetailedRomSchema, DownloadCategory } from "@/__generated__";
import { useCan } from "@/v2/composables/useCan";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import DownloadCategoryEditor from "./DownloadCategoryEditor.vue";
import FileRow from "./FileRow.vue";
import FilesSummary from "./FilesSummary.vue";
import type { CategoryChoice } from "./downloadCategoryPresentation";
import { useFilesTabBrowser } from "./useFilesTabBrowser";
import { useFilesTabNavigation } from "./useFilesTabNavigation";
import { useFilesTabSelection } from "./useFilesTabSelection";

defineOptions({ inheritAttrs: false });

const props = defineProps<{
  rom: DetailedRomSchema;
  refresh?: () => Promise<boolean>;
}>();
const { t } = useI18n();
const snackbar = useSnackbar();
const route = useRoute();
const router = useRouter();
const { folderMeta: FOLDER_META } = useFilesTabBrowser(t);
const canEdit = useCan("rom.edit");
const categoryEditorOpen = ref(false);
const categoryEditorFiles = ref<
  {
    id: number;
    file_name: string;
    category: DownloadCategory | null;
  }[]
>([]);
const categorySaving = ref(false);
const focusedFilePath = toRef(route.query, "file");
const {
  canMarkManual,
  clearComponentFilter,
  displayPath,
  downloadCategory,
  effectiveCategory,
  filteredFiles,
  markManual,
  markingManualFileId,
  relativePath,
  selectedComponent,
  subTab,
  subtabDefs,
} = useFilesTabNavigation({
  rom: toRef(props, "rom"),
  refresh: props.refresh,
  route,
  router,
  folderMeta: FOLDER_META,
  canEdit,
  t,
  snackbar,
});

const {
  clearSelection,
  copyFileLink,
  copySelectedLink,
  downloadFile,
  downloadSelected,
  filteredCount,
  isSelected,
  selectedCount,
  selectedFiles,
  toggleFile,
  toggleVisible,
  visibleAllSelected,
  visibleSomeSelected,
} = useFilesTabSelection({
  rom: toRef(props, "rom"),
  filteredFiles,
  subTab,
  t,
  snackbar,
});

function editCategory(files: typeof categoryEditorFiles.value) {
  if (!canEdit.value || files.length === 0) return;
  categoryEditorFiles.value = files;
  categoryEditorOpen.value = true;
}

function isFocusedFile(file: Parameters<typeof relativePath>[0]) {
  return focusedFilePath.value === relativePath(file);
}

async function saveCategory(category: CategoryChoice, resetToDetected = false) {
  if (categorySaving.value || categoryEditorFiles.value.length === 0) return;
  categorySaving.value = true;
  const results = await Promise.allSettled(
    categoryEditorFiles.value.map((file) =>
      romApi.setFileDownloadCategory({
        romId: props.rom.id,
        fileId: file.id,
        category,
        resetToDetected,
      }),
    ),
  );
  const failures = results.filter(
    (result) => result.status === "rejected",
  ).length;
  if (failures === 0) {
    await props.refresh?.();
    categoryEditorOpen.value = false;
    snackbar.success(t("common.save"), { icon: "mdi-check-bold" });
  } else {
    snackbar.error(t("rom.manual-assignment-failed"), {
      icon: "mdi-close-circle",
    });
    await props.refresh?.();
  }
  categorySaving.value = false;
}
</script>

<template>
  <div class="r-v2-files">
    <aside class="r-v2-files__sidebar">
      <ul
        class="r-v2-files__subtabs"
        role="tablist"
        aria-orientation="vertical"
      >
        <li v-for="tab in subtabDefs" :key="tab.id" class="r-v2-files__subtab">
          <button
            type="button"
            role="tab"
            class="r-v2-files__subtab-btn"
            :class="{
              'r-v2-files__subtab-btn--active': subTab === tab.id,
            }"
            :aria-selected="subTab === tab.id"
            @click="subTab = tab.id"
          >
            <ZAIcon :icon="tab.icon" size="16" />
            <span class="r-v2-files__subtab-label">{{ tab.label }}</span>
            <span v-if="tab.count > 0" class="r-v2-files__subtab-badge">
              {{ tab.count }}
            </span>
          </button>
        </li>
      </ul>
    </aside>

    <div class="r-v2-files__content">
      <div v-if="selectedComponent" class="r-v2-files__component-filter">
        <strong
          >{{ t("rom.files") }}: {{ selectedComponent.relative_path }}</strong
        >
        <ZABtn variant="text" size="small" @click="clearComponentFilter">
          {{ t("common.clear") }}
        </ZABtn>
      </div>
      <FilesSummary v-if="!rom.has_simple_single_file" :rom="rom" />

      <!-- Selection toolbar — pinned above the list. Always visible
           so the select-all checkbox stays predictable; the per-
           selection action buttons fade in only when something is
           checked. -->
      <div v-if="filteredFiles.length > 0" class="r-v2-files__toolbar">
        <div class="r-v2-files__toolbar-select">
          <ZACheckbox
            :model-value="visibleAllSelected"
            :indeterminate="visibleSomeSelected"
            size="sm"
            hide-details
            @update:model-value="toggleVisible"
          />
          <span class="r-v2-files__toolbar-status">
            <template v-if="selectedCount > 0">
              {{
                t("rom.files-selected-of", {
                  selected: selectedCount,
                  total: filteredCount,
                })
              }}
            </template>
            <template v-else>
              {{
                t("rom.files-count-n", filteredCount, {
                  named: { n: filteredCount },
                })
              }}
            </template>
          </span>
        </div>

        <div v-if="selectedCount > 0" class="r-v2-files__toolbar-actions">
          <ZABtn
            v-if="canEdit"
            variant="outlined"
            prepend-icon="mdi-pencil"
            size="small"
            @click="
              editCategory(
                selectedFiles.map((file) => ({
                  id: file.id,
                  file_name: file.file_name,
                  category: downloadCategory(file),
                })),
              )
            "
          >
            {{ t("common.edit") }}
          </ZABtn>
          <ZABtn
            variant="outlined"
            prepend-icon="mdi-cloud-download-outline"
            size="small"
            @click="downloadSelected"
          >
            {{ t("rom.download-selected") }}
          </ZABtn>
          <ZABtn
            variant="outlined"
            prepend-icon="mdi-link-variant"
            size="small"
            @click="copySelectedLink"
          >
            {{ t("rom.copy-link-action") }}
          </ZABtn>
          <ZABtn
            variant="text"
            prepend-icon="mdi-close"
            size="small"
            @click="clearSelection"
          >
            {{ t("common.clear") }}
          </ZABtn>
        </div>
      </div>

      <!-- File list / empty state. -->
      <ZAEmptyState
        v-if="filteredFiles.length === 0"
        icon="mdi-folder-off-outline"
        :title="t('rom.no-files-in-category')"
        :hint="t('rom.no-files-in-category-hint')"
      />

      <ul v-else class="r-v2-files__list">
        <FileRow
          v-for="(file, i) in filteredFiles"
          :key="file.id"
          class="r-v2-asset-fade"
          :style="{ '--asset-fade-i': i }"
          :file="file"
          :category="effectiveCategory(file)"
          :display-path="displayPath(file)"
          :relative-path="relativePath(file)"
          :selected="isSelected(file)"
          :class="{ 'r-v2-file-row--focused': isFocusedFile(file) }"
          :show-row-icon="subTab === 'all'"
          :show-category-badge="subTab === 'all'"
          :can-mark-manual="canMarkManual(file)"
          :can-edit-category="canEdit"
          :marking-manual="markingManualFileId === file.id"
          @toggle="toggleFile(file)"
          @download="downloadFile(file)"
          @copy-link="copyFileLink(file)"
          @mark-manual="markManual(file)"
          @edit-category="
            editCategory([
              {
                id: file.id,
                file_name: file.file_name,
                category: downloadCategory(file),
              },
            ])
          "
        />
      </ul>
    </div>
    <DownloadCategoryEditor
      v-model="categoryEditorOpen"
      :files="categoryEditorFiles"
      :loading="categorySaving"
      @save="saveCategory"
    />
  </div>
</template>

<style src="./FilesTab.css" scoped />
