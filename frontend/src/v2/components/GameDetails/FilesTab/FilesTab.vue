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
import { computed, ref, toRef, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  DetailedRomSchema,
  PcComponentSchema,
  RomFileCategory,
  RomFileSchema,
} from "@/__generated__";
import { useCan } from "@/v2/composables/useCan";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import FileRow from "./FileRow.vue";
import FilesSummary from "./FilesSummary.vue";
import { useFilesTabBrowser } from "./useFilesTabBrowser";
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
const markingManualFileId = ref<number | null>(null);

const ROOT = "__root__" as const;
type Subtab = "all" | typeof ROOT | string;

// ---------- File ordering + folder extraction ----------
// Sort by relative path so multi-disc / nested layouts stay stable
// across re-renders.
const files = computed<RomFileSchema[]>(() => {
  const arr = [...(props.rom.files ?? [])];
  arr.sort((a, b) => relativePath(a).localeCompare(relativePath(b)));
  return arr;
});

function relativePath(file: RomFileSchema): string {
  return (
    file.full_path.replace(props.rom.full_path, "").replace(/^\//, "") ||
    file.file_name
  );
}

const componentCategories = computed(() => {
  const categories = new Map<string, string>();
  for (const component of props.rom.components ?? []) {
    for (const member of component.manifest_members) {
      if (member.download_category) {
        categories.set(member.relative_path, member.download_category);
      }
    }
  }
  return categories;
});

function effectiveCategory(file: RomFileSchema): RomFileCategory | null {
  const category = componentCategories.value.get(relativePath(file));
  if (category === "manual") return "manual";
  if (category === "soundtrack") return "soundtrack";
  if (category === "dlcs" || category === "expansions") return "dlc";
  if (category === "updates_patches") return "update";
  if (category === "main_game") return "game";
  return file.category;
}

const wrapperDirectory = computed(() => {
  const paths = files.value.map(relativePath);
  const first = paths[0]?.split("/")[0];
  if (
    !first ||
    paths.length < 2 ||
    paths.some((path) => !path.startsWith(`${first}/`))
  ) {
    return null;
  }
  return paths.some((path) => {
    const nestedFolder = path
      .slice(first.length + 1)
      .split("/")[0]
      .toLowerCase();
    return Boolean(FOLDER_META.value[nestedFolder]);
  })
    ? first
    : null;
});

function navigationPath(file: RomFileSchema): string {
  const rel = relativePath(file);
  const wrapper = wrapperDirectory.value;
  return wrapper && rel.startsWith(`${wrapper}/`)
    ? rel.slice(wrapper.length + 1)
    : rel;
}

// Path rendered in each row. Inside a folder subtab the folder name is
// already the subtab title — strip the prefix so rows lead with the
// filename. The full relative path stays available via `relativePath`
// for aria-labels / hover titles.
function displayPath(file: RomFileSchema): string {
  if (subTab.value === "all") return navigationPath(file);
  const folder = fileFolder(file);
  if (folder === ROOT || folder.startsWith("@category:"))
    return navigationPath(file);
  const rel = navigationPath(file);
  const prefix = `${folder}/`;
  return rel.startsWith(prefix) ? rel.slice(prefix.length) : rel;
}

// First path segment of a file's relative path. Files sitting directly
// under the ROM root get the sentinel `ROOT` key so they collapse into
// a single "Root" subtab.
function fileFolder(file: RomFileSchema): string {
  const category = effectiveCategory(file);
  if (category === "manual" || category === "soundtrack") {
    return `@category:${category}`;
  }
  const rel = navigationPath(file);
  const slash = rel.indexOf("/");
  if (slash < 0) return ROOT;
  return rel.slice(0, slash);
}

const filesByFolder = computed(() => {
  const map = new Map<string, RomFileSchema[]>();
  for (const f of files.value) {
    const key = fileFolder(f);
    const bucket = map.get(key);
    if (bucket) bucket.push(f);
    else map.set(key, [f]);
  }
  return map;
});

// Resolve a folder key to its display metadata. Folder names matching
// a known entry in `FOLDER_META` (case-insensitive, singular or
// plural) inherit a dedicated label + icon; otherwise fall back to a
// generic folder icon and the raw folder name (preserving the on-disk
// casing).
function folderMeta(folder: string): { label: string; icon: string } | null {
  if (folder.startsWith("@category:")) {
    return FOLDER_META.value[folder.slice("@category:".length)] ?? null;
  }
  return FOLDER_META.value[folder.toLowerCase()] ?? null;
}

function folderLabel(folder: string): string {
  if (folder === ROOT) return t("rom.folder-root");
  return folderMeta(folder)?.label ?? folder;
}

function folderIcon(folder: string): string {
  if (folder === ROOT) return "mdi-folder-home-outline";
  return folderMeta(folder)?.icon ?? "mdi-folder-outline";
}

interface SubtabDef {
  id: Subtab;
  label: string;
  icon: string;
  count: number;
}

const subtabDefs = computed<SubtabDef[]>(() => {
  const out: SubtabDef[] = [
    {
      id: "all",
      label: t("rom.all-files"),
      icon: "mdi-folder-multiple-outline",
      count: files.value.length,
    },
  ];
  // Root always sits right after "All files" so the user's eye lands
  // on the most common entry point first; remaining folders follow
  // alphabetically by display label.
  const rootList = filesByFolder.value.get(ROOT);
  // A lone root bucket is exactly the "All files" view. Avoid rendering two
  // navigation choices that select the same single-file list.
  if (rootList && rootList.length > 0 && filesByFolder.value.size > 1) {
    out.push({
      id: ROOT,
      label: t("rom.folder-root"),
      icon: folderIcon(ROOT),
      count: rootList.length,
    });
  }
  const folders = [...filesByFolder.value.keys()]
    .filter((f) => f !== ROOT)
    .sort((a, b) => folderLabel(a).localeCompare(folderLabel(b)));
  for (const folder of folders) {
    out.push({
      id: folder,
      label: folderLabel(folder),
      icon: folderIcon(folder),
      count: filesByFolder.value.get(folder)?.length ?? 0,
    });
  }
  return out;
});

const validSubtabIds = computed(
  () => new Set(subtabDefs.value.map((s) => s.id)),
);

// ---------- Subtab state (URL-persisted via `?subtab=`) ----------
function readSubtabFromRoute(): Subtab {
  const raw = route.query.subtab;
  if (typeof raw === "string" && validSubtabIds.value.has(raw as Subtab)) {
    return raw as Subtab;
  }
  return "all";
}

const subTab = ref<Subtab>(readSubtabFromRoute());

const selectedComponent = computed<PcComponentSchema | null>(() => {
  const raw = route.query.component;
  if (typeof raw !== "string") return null;
  const id = Number.parseInt(raw, 10);
  if (!Number.isSafeInteger(id)) return null;
  return props.rom.components?.find((component) => component.id === id) ?? null;
});

const selectedComponentPaths = computed(
  () =>
    new Set(
      selectedComponent.value?.manifest_members.map(
        (member) => member.relative_path,
      ) ?? [],
    ),
);

function clearComponentFilter() {
  const query = { ...route.query };
  delete query.component;
  void router.replace({ path: route.path, query });
}

function canMarkManual(file: RomFileSchema): boolean {
  return (
    canEdit.value &&
    effectiveCategory(file) !== "manual" &&
    /\.pdf$/i.test(file.file_name)
  );
}

async function markManual(file: RomFileSchema) {
  if (!canMarkManual(file) || markingManualFileId.value !== null) return;
  markingManualFileId.value = file.id;
  try {
    await romApi.setFileDownloadCategory({
      romId: props.rom.id,
      fileId: file.id,
      category: "manual",
    });
    await props.refresh?.();
  } catch {
    snackbar.error(t("common.error"), { icon: "mdi-close-circle" });
  } finally {
    markingManualFileId.value = null;
  }
}

// If the currently-selected subtab no longer has files (e.g. after a
// rom refresh dropped that category), snap back to "all" so the user
// isn't staring at an empty pane.
watch(
  validSubtabIds,
  (ids) => {
    if (!ids.has(subTab.value)) subTab.value = "all";
  },
  { flush: "post" },
);

watch(subTab, (value) => {
  if (route.query.subtab !== value) {
    router.replace({
      path: route.path,
      query: { ...route.query, subtab: value },
    });
  }
});

watch(
  () => route.query.subtab,
  (value) => {
    if (
      typeof value === "string" &&
      validSubtabIds.value.has(value as Subtab) &&
      value !== subTab.value
    ) {
      subTab.value = value as Subtab;
    }
  },
);

// When the user navigates away from the Files tab, drop the subtab
// param so it doesn't leak onto sibling tabs (mirrors MediaTab).
watch(
  () => route.query.tab,
  (value) => {
    if (value !== "files" && (route.query.subtab || route.query.component)) {
      const rest = { ...route.query };
      delete rest.subtab;
      delete rest.component;
      router.replace({ path: route.path, query: rest });
    }
  },
);

// ---------- Filtered file list (driven by the active subtab) ----------
// "All files": Root first, then each present folder in alphabetical
// order (by label). Inside every bucket, files keep the path-based
// order from `files`. Folder-specific subtabs inherit that order
// directly from `filesByFolder`.
const filteredFiles = computed<RomFileSchema[]>(() => {
  let subtabFiles: RomFileSchema[];
  if (subTab.value !== "all") {
    subtabFiles = filesByFolder.value.get(subTab.value as string) ?? [];
  } else {
    subtabFiles = [];
    const rootList = filesByFolder.value.get(ROOT);
    if (rootList) subtabFiles.push(...rootList);
    const folders = [...filesByFolder.value.keys()]
      .filter((f) => f !== ROOT)
      .sort((a, b) => folderLabel(a).localeCompare(folderLabel(b)));
    for (const folder of folders) {
      subtabFiles.push(...(filesByFolder.value.get(folder) ?? []));
    }
  }
  if (!selectedComponent.value) return subtabFiles;
  return subtabFiles.filter((file) =>
    selectedComponentPaths.value.has(relativePath(file)),
  );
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
          :show-row-icon="subTab === 'all'"
          :show-category-badge="subTab === 'all'"
          :can-mark-manual="canMarkManual(file)"
          :marking-manual="markingManualFileId === file.id"
          @toggle="toggleFile(file)"
          @download="downloadFile(file)"
          @copy-link="copyFileLink(file)"
          @mark-manual="markManual(file)"
        />
      </ul>
    </div>
  </div>
</template>

<style src="./FilesTab.css" scoped />
