import { computed, ref, watch, type ComputedRef, type Ref } from "vue";
import type { RouteLocationNormalizedLoaded, Router } from "vue-router";
import type {
  DetailedRomSchema,
  DownloadCategory,
  PcComponentSchema,
  RomFileCategory,
  RomFileSchema,
} from "@/__generated__";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import { catalogRelativeFilePath } from "@/v2/utils/catalogPath";

type Translate = (key: string) => string;
type Notify = {
  error: (message: string, options: { icon: string }) => void;
};
type FolderMeta = Record<string, { label: string; icon: string }>;
type EffectiveFileCategory = RomFileCategory | "unassigned";

const ROOT = "__root__" as const;
type Subtab = "all" | typeof ROOT | string;

interface FilesTabNavigationOptions {
  rom: Ref<DetailedRomSchema>;
  refresh?: () => Promise<boolean>;
  route: RouteLocationNormalizedLoaded;
  router: Router;
  folderMeta: ComputedRef<FolderMeta>;
  canEdit: Ref<boolean>;
  t: Translate;
  snackbar: Notify;
}

interface SubtabDef {
  id: Subtab;
  label: string;
  icon: string;
  count: number;
}

/**
 * Owns FilesTab's path grouping, route-persisted subtab and manual PDF
 * assignment. Rendering stays in FilesTab so route and category behavior have
 * one reusable source without duplicating the feature UI.
 */
export function useFilesTabNavigation({
  rom,
  refresh,
  route,
  router,
  folderMeta: folderMetaByName,
  canEdit,
  t,
  snackbar,
}: FilesTabNavigationOptions) {
  const markingManualFileId = ref<number | null>(null);

  const relativePath = (file: RomFileSchema): string =>
    catalogRelativeFilePath(rom.value, file);

  const files = computed<RomFileSchema[]>(() =>
    [...(rom.value.files ?? [])].sort((a, b) =>
      relativePath(a).localeCompare(relativePath(b)),
    ),
  );

  const componentCategories = computed(() => {
    const categories = new Map<string, DownloadCategory>();
    for (const component of rom.value.components ?? []) {
      for (const member of component.manifest_members) {
        if (member.download_category) {
          categories.set(member.relative_path, member.download_category);
        }
      }
    }
    return categories;
  });

  function effectiveCategory(
    file: RomFileSchema,
  ): EffectiveFileCategory | null {
    const category = componentCategories.value.get(relativePath(file));
    if (category === "manual") return "manual";
    if (category === "soundtrack") return "soundtrack";
    if (category === "dlcs" || category === "expansions") return "dlc";
    if (category === "updates_patches") return "update";
    if (category === "main_game") return "game";
    if (category === "unassigned") return "unassigned";
    return file.category;
  }

  function downloadCategory(file: RomFileSchema): DownloadCategory | null {
    return componentCategories.value.get(relativePath(file)) ?? null;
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
      return Boolean(folderMetaByName.value[nestedFolder]);
    })
      ? first
      : null;
  });

  function navigationPath(file: RomFileSchema): string {
    const relative = relativePath(file);
    const wrapper = wrapperDirectory.value;
    return wrapper && relative.startsWith(`${wrapper}/`)
      ? relative.slice(wrapper.length + 1)
      : relative;
  }

  function fileFolder(file: RomFileSchema): string {
    if (effectiveCategory(file) === "unassigned") return "@category:unassigned";
    const category = effectiveCategory(file);
    if (category === "manual" || category === "soundtrack") {
      return `@category:${category}`;
    }
    const relative = navigationPath(file);
    const slash = relative.indexOf("/");
    return slash < 0 ? ROOT : relative.slice(0, slash);
  }

  const filesByFolder = computed(() => {
    const folders = new Map<string, RomFileSchema[]>();
    for (const file of files.value) {
      const folder = fileFolder(file);
      const bucket = folders.get(folder);
      if (bucket) bucket.push(file);
      else folders.set(folder, [file]);
    }
    return folders;
  });

  function folderMeta(folder: string) {
    if (folder.startsWith("@category:")) {
      return folderMetaByName.value[folder.slice("@category:".length)] ?? null;
    }
    return folderMetaByName.value[folder.toLowerCase()] ?? null;
  }

  function folderLabel(folder: string): string {
    return folder === ROOT
      ? t("rom.folder-root")
      : (folderMeta(folder)?.label ?? folder);
  }

  function folderIcon(folder: string): string {
    return folder === ROOT
      ? "mdi-folder-home-outline"
      : (folderMeta(folder)?.icon ?? "mdi-folder-outline");
  }

  const subtabDefs = computed<SubtabDef[]>(() => {
    const definitions: SubtabDef[] = [
      {
        id: "all",
        label: t("rom.all-files"),
        icon: "mdi-folder-multiple-outline",
        count: files.value.length,
      },
    ];
    const rootFiles = filesByFolder.value.get(ROOT);
    if (rootFiles && rootFiles.length > 0 && filesByFolder.value.size > 1) {
      definitions.push({
        id: ROOT,
        label: t("rom.folder-root"),
        icon: folderIcon(ROOT),
        count: rootFiles.length,
      });
    }
    const folders = [...filesByFolder.value.keys()]
      .filter((folder) => folder !== ROOT)
      .sort((a, b) => folderLabel(a).localeCompare(folderLabel(b)));
    for (const folder of folders) {
      definitions.push({
        id: folder,
        label: folderLabel(folder),
        icon: folderIcon(folder),
        count: filesByFolder.value.get(folder)?.length ?? 0,
      });
    }
    return definitions;
  });

  const validSubtabIds = computed(
    () => new Set(subtabDefs.value.map((tab) => tab.id)),
  );
  const readSubtabFromRoute = (): Subtab => {
    const value = route.query.subtab;
    return typeof value === "string" && validSubtabIds.value.has(value)
      ? value
      : "all";
  };
  const subTab = ref<Subtab>(readSubtabFromRoute());

  const selectedComponent = computed<PcComponentSchema | null>(() => {
    const value = route.query.component;
    if (typeof value !== "string") return null;
    const id = Number.parseInt(value, 10);
    if (!Number.isSafeInteger(id)) return null;
    return (
      rom.value.components?.find((component) => component.id === id) ?? null
    );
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

  function displayPath(file: RomFileSchema): string {
    if (subTab.value === "all") return navigationPath(file);
    const folder = fileFolder(file);
    if (folder === ROOT || folder.startsWith("@category:"))
      return navigationPath(file);
    const relative = navigationPath(file);
    const prefix = `${folder}/`;
    return relative.startsWith(prefix)
      ? relative.slice(prefix.length)
      : relative;
  }

  const filteredFiles = computed<RomFileSchema[]>(() => {
    let subtabFiles: RomFileSchema[];
    if (subTab.value !== "all") {
      subtabFiles = filesByFolder.value.get(subTab.value) ?? [];
    } else {
      subtabFiles = [...(filesByFolder.value.get(ROOT) ?? [])];
      const folders = [...filesByFolder.value.keys()]
        .filter((folder) => folder !== ROOT)
        .sort((a, b) => folderLabel(a).localeCompare(folderLabel(b)));
      for (const folder of folders)
        subtabFiles.push(...(filesByFolder.value.get(folder) ?? []));
    }
    return selectedComponent.value
      ? subtabFiles.filter((file) =>
          selectedComponentPaths.value.has(relativePath(file)),
        )
      : subtabFiles;
  });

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
        romId: rom.value.id,
        fileId: file.id,
        category: "manual",
      });
      await refresh?.();
    } catch {
      snackbar.error(t("rom.manual-assignment-failed"), {
        icon: "mdi-close-circle",
      });
    } finally {
      markingManualFileId.value = null;
    }
  }

  watch(
    validSubtabIds,
    (ids) => {
      if (!ids.has(subTab.value)) subTab.value = "all";
    },
    { flush: "post" },
  );
  watch(subTab, (value) => {
    if (route.query.subtab !== value) {
      void router.replace({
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
        validSubtabIds.value.has(value) &&
        value !== subTab.value
      ) {
        subTab.value = value;
      }
    },
  );
  watch(
    () => route.query.tab,
    (value) => {
      if (value !== "files" && (route.query.subtab || route.query.component)) {
        const query = { ...route.query };
        delete query.subtab;
        delete query.component;
        void router.replace({ path: route.path, query });
      }
    },
  );
  watch(
    () => route.query.file,
    (value) => {
      if (
        typeof value === "string" &&
        files.value.some((file) => relativePath(file) === value) &&
        subTab.value !== "all"
      ) {
        subTab.value = "all";
      }
    },
    { immediate: true },
  );

  return {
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
  };
}
