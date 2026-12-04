import axios from "axios";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { ROUTES } from "@/plugins/router";
import { useCan } from "@/v2/composables/useCan";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import { PROJECT_NAME } from "@/v2/config/project";
import storageApi from "@/v2/data/adapters/legacy/services/api/storage";
import storePlatforms from "@/v2/data/adapters/legacy/stores/platforms";

interface Draft {
  rootId: number | null;
  relativePath: string;
  testedKey: string | null;
}

export function usePlatformStorageMapping() {
  const { t } = useI18n();
  const route = useRoute();
  const router = useRouter();
  const platformsStore = storePlatforms();
  const snackbar = useSnackbar();
  const confirm = useConfirm();
  const canAdmin = useCan("app.admin");

  const roots = ref<Awaited<ReturnType<typeof storageApi.getRoots>>["data"]>(
    [],
  );
  const mapping = ref<
    Awaited<ReturnType<typeof storageApi.getMapping>>["data"] | null
  >(null);
  const preview = ref<
    Awaited<ReturnType<typeof storageApi.getPreview>>["data"] | null
  >(null);
  const stalePreview = ref<
    Awaited<ReturnType<typeof storageApi.getPreview>>["data"] | null
  >(null);
  const entries = ref<
    Awaited<ReturnType<typeof storageApi.browseRoot>>["data"]["entries"]
  >([]);
  const loading = ref(true);
  const browsing = ref(false);
  const saving = ref(false);
  const testing = ref(false);
  const refreshingPreview = ref(false);
  const removing = ref(false);
  const errorState = ref<"forbidden" | "unreachable" | "generic" | null>(null);
  const editing = ref(false);
  const step = ref(1);
  const currentPath = ref("");
  const draft = ref<Draft>({ rootId: null, relativePath: "", testedKey: null });

  const platformId = computed(() => Number(route.params.platformId));
  const platform = computed(() =>
    platformsStore.allPlatforms.find(
      (candidate) => candidate.id === platformId.value,
    ),
  );
  const selectedRoot = computed(() =>
    roots.value.find((root) => root.id === draft.value.rootId),
  );
  const testKey = computed(() =>
    draft.value.rootId === null
      ? null
      : `${draft.value.rootId}:${draft.value.relativePath}`,
  );
  const tested = computed(() => draft.value.testedKey === testKey.value);
  const breadcrumbs = computed(() =>
    currentPath.value ? currentPath.value.split("/").filter(Boolean) : [],
  );
  const previewLabel = computed(() => {
    if (!preview.value)
      return t("storage.preview-missing", "No preview has been started.");
    if (preview.value.state === "pending")
      return t(
        "storage.preview-pending",
        "Preview started. The mapping remains active.",
      );
    if (preview.value.stale)
      return t(
        "storage.preview-stale",
        "Preview is stale. Start a current preview.",
      );
    const observed =
      preview.value.observed_files + preview.value.observed_directories;
    if (preview.value.state === "partial")
      return t(
        "storage.preview-partial",
        `At least ${observed} entries were observed.`,
      );
    return t("storage.preview-complete", `${observed} entries were observed.`);
  });

  function safeMessage(error: unknown, fallback: string) {
    if (!axios.isAxiosError(error)) return fallback;
    if (error.response?.status === 403)
      return t(
        "storage.forbidden",
        "Storage administration requires administrator access.",
      );
    const detail = error.response?.data?.detail;
    if (typeof detail === "object" && detail && "message" in detail)
      return String(detail.message);
    return fallback;
  }

  function isMissingMappingError(error: unknown) {
    return (
      axios.isAxiosError(error) &&
      error.response?.status === 409 &&
      error.response?.data?.detail?.code === "platform_mapping_missing"
    );
  }

  let previewPollTimer: ReturnType<typeof setTimeout> | null = null;
  function clearPreviewPoll() {
    if (previewPollTimer !== null) {
      clearTimeout(previewPollTimer);
      previewPollTimer = null;
    }
  }
  function schedulePreviewPoll(mappingId: number) {
    clearPreviewPoll();
    previewPollTimer = setTimeout(async () => {
      previewPollTimer = null;
      if (!mapping.value || mapping.value.id !== mappingId) return;
      await loadPreview(mappingId);
    }, 1000);
  }
  async function ensurePlatforms() {
    if (platformsStore.allPlatforms.length === 0)
      await platformsStore.fetchPlatforms();
  }
  async function loadPreview(mappingId: number) {
    try {
      preview.value = (await storageApi.getPreview(mappingId)).data;
      if (preview.value.state === "pending") schedulePreviewPoll(mappingId);
      else clearPreviewPoll();
    } catch (error) {
      if (!axios.isAxiosError(error) || error.response?.status !== 404)
        snackbar.error(
          safeMessage(
            error,
            t("storage.preview-error", "Could not load preview."),
          ),
        );
    }
  }
  async function loadMapping() {
    clearPreviewPoll();
    mapping.value = null;
    preview.value = null;
    try {
      mapping.value = (await storageApi.getMapping(platformId.value)).data;
      await loadPreview(mapping.value.id);
    } catch (error) {
      if (
        (axios.isAxiosError(error) && error.response?.status === 404) ||
        isMissingMappingError(error)
      )
        return;
      errorState.value =
        axios.isAxiosError(error) && error.response?.status === 403
          ? "forbidden"
          : "generic";
    }
  }
  async function loadRoots() {
    try {
      roots.value = (await storageApi.getRoots()).data;
    } catch (error) {
      errorState.value =
        axios.isAxiosError(error) && error.response?.status === 403
          ? "forbidden"
          : "unreachable";
    }
  }
  async function reload() {
    loading.value = true;
    errorState.value = null;
    await Promise.all([ensurePlatforms(), loadRoots(), loadMapping()]);
    loading.value = false;
  }
  async function browse(path = "") {
    if (draft.value.rootId === null) return;
    browsing.value = true;
    try {
      const { data } = await storageApi.browseRoot(draft.value.rootId, path);
      currentPath.value = path;
      entries.value = data.entries;
    } catch (error) {
      errorState.value = "unreachable";
      snackbar.error(
        safeMessage(
          error,
          t("storage.browse-error", "This folder could not be opened."),
        ),
      );
    } finally {
      browsing.value = false;
    }
  }
  function beginEdit() {
    draft.value = {
      rootId:
        mapping.value?.storage_root_id ??
        roots.value.find((root) => root.active)?.id ??
        null,
      relativePath: mapping.value?.relative_path ?? "",
      testedKey: null,
    };
    currentPath.value = draft.value.relativePath;
    editing.value = true;
    step.value = 1;
    if (draft.value.rootId !== null) void browse(currentPath.value);
  }
  function chooseRoot(rootId: number) {
    draft.value.rootId = rootId;
    draft.value.relativePath = "";
    draft.value.testedKey = null;
    currentPath.value = "";
    step.value = 2;
    void browse();
  }
  function selectCurrentFolder() {
    draft.value.relativePath = currentPath.value;
    draft.value.testedKey = null;
    step.value = 3;
  }
  async function testDraft() {
    if (draft.value.rootId === null) return;
    testing.value = true;
    try {
      await storageApi.testMapping({
        platform_id: platformId.value,
        storage_root_id: draft.value.rootId,
        relative_path: draft.value.relativePath,
        ...(mapping.value ? { mapping_id: mapping.value.id } : {}),
      });
      draft.value.testedKey = testKey.value;
      step.value = 4;
      snackbar.success(
        t("storage.test-success", "Storage selection passed the safety test."),
      );
    } catch (error) {
      snackbar.error(
        safeMessage(
          error,
          t(
            "storage.test-failed",
            "The selected folder did not pass the safety test.",
          ),
        ),
      );
    } finally {
      testing.value = false;
    }
  }
  async function refreshScannablePlatforms() {
    try {
      await platformsStore.refreshScannablePlatforms();
    } catch (error) {
      snackbar.error(
        safeMessage(error, t("common.error", "Something went wrong")),
      );
    }
  }
  async function refreshPreview() {
    if (!mapping.value || refreshingPreview.value) return;
    refreshingPreview.value = true;
    try {
      stalePreview.value = preview.value;
      preview.value = (await storageApi.refreshPreview(mapping.value.id)).data;
      if (preview.value.state === "pending")
        schedulePreviewPoll(mapping.value.id);
    } catch (error) {
      snackbar.error(
        safeMessage(
          error,
          t(
            "storage.preview-error",
            "The mapping was saved, but its preview could not be started.",
          ),
        ),
      );
    } finally {
      refreshingPreview.value = false;
    }
  }
  async function saveDraft() {
    if (draft.value.rootId === null || !tested.value || saving.value) return;
    saving.value = true;
    try {
      const saved = mapping.value
        ? await storageApi.updateMapping(mapping.value.id, {
            storage_root_id: draft.value.rootId,
            relative_path: draft.value.relativePath,
            expected_version: mapping.value.version,
          })
        : await storageApi.createMapping({
            platform_id: platformId.value,
            storage_root_id: draft.value.rootId,
            relative_path: draft.value.relativePath,
          });
      mapping.value = saved.data;
      stalePreview.value = preview.value;
      editing.value = false;
      await refreshScannablePlatforms();
      await refreshPreview();
      snackbar.success(t("storage.saved", "Storage mapping saved."));
    } catch (error) {
      snackbar.error(
        safeMessage(
          error,
          t(
            "storage.save-failed",
            "The mapping changed or could not be saved. Review and retry.",
          ),
        ),
      );
    } finally {
      saving.value = false;
    }
  }
  async function removeCurrentMapping() {
    if (!mapping.value || removing.value) return;
    try {
      const consequences = await storageApi.removalConsequences(
        mapping.value.id,
        mapping.value.version,
      );
      const accepted = await confirm({
        title: t("storage.remove-title", "Remove storage mapping"),
        body: t(
          "storage.remove-body",
          `This removes only ${PROJECT_NAME}'s mapping. Original files remain unchanged.`,
        ),
        confirmText: t("storage.remove", "Remove mapping"),
        tone: "danger",
      });
      if (!accepted) return;
      removing.value = true;
      await storageApi.removeMapping(
        mapping.value.id,
        mapping.value.version,
        consequences.data.retained_visible_unreachable_catalog_count,
      );
      mapping.value = null;
      preview.value = null;
      await refreshScannablePlatforms();
      snackbar.success(
        t(
          "storage.removed",
          "Storage mapping removed. Original files were not changed.",
        ),
      );
    } catch (error) {
      snackbar.error(
        safeMessage(
          error,
          t(
            "storage.remove-failed",
            "The mapping could not be removed. Reload and review it.",
          ),
        ),
      );
    } finally {
      removing.value = false;
    }
  }
  function cancelEdit() {
    editing.value = false;
    draft.value = { rootId: null, relativePath: "", testedKey: null };
  }
  function goBack() {
    router.push({
      name: ROUTES.PLATFORM,
      params: { platform: platformId.value },
    });
  }

  watch(platformId, () => void reload());
  onBeforeUnmount(clearPreviewPoll);
  onMounted(() => void reload());

  return {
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
  };
}
