// Scan UI for library discovery, metadata-only, media-only, and hash operations.
// Scan socket events are wired globally by AppLayout; this view owns presentation.
import { storeToRefs } from "pinia";
import { computed, onMounted, ref, watch } from "vue";
import type { InjectionKey, ShallowUnwrapRef } from "vue";
import { useI18n } from "vue-i18n";
import { ROUTES } from "@/plugins/router";
import { useCan } from "@/v2/composables/useCan";
import { useLibraryOperation } from "@/v2/composables/useLibraryOperation";
import { useScanProviders } from "@/v2/composables/useScanProviders";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import storeConfig from "@/v2/data/adapters/legacy/stores/config";
import storePlatforms from "@/v2/data/adapters/legacy/stores/platforms";
import storeScanning from "@/v2/data/adapters/legacy/stores/scanning";
import type { OperationScope, SubfolderScanRequest } from "@/v2/data/contracts";
import { getDirectFolderMappingReadiness } from "@/v2/data/directFolderMappingReadiness";
import {
  buildLibraryScanRequest,
  resolveMediaOnlyScope,
} from "@/v2/data/operations";
import { createUuid } from "@/v2/utils/uuid";

export type ScanView = ShallowUnwrapRef<ReturnType<typeof useScanView>>;
export const scanViewKey: InjectionKey<ScanView> = Symbol("scanView");

export function useScanView() {
  const { t, locale } = useI18n();
  const scanningStore = storeScanning();
  const libraryOperation = useLibraryOperation();
  const {
    snapshot,
    checking,
    uncertain,
    disconnected,
    reconciling,
    actionError,
    status,
    busy,
    hasMore,
    loadingMore,
  } = libraryOperation;
  const canManageScan = useCan("library.scan");
  const snackbar = useSnackbar();
  const { scanning, scanningPlatforms, scanStats } = storeToRefs(scanningStore);
  const platformsStore = storePlatforms();
  const { scannablePlatforms } = storeToRefs(platformsStore);
  const configStore = storeConfig();
  const { config } = storeToRefs(configStore);
  const platformsToScan = ref<string[]>([]);
  const mappingReadiness = ref<"loading" | "ready" | "blocked" | "error">(
    "loading",
  );
  const mappingReady = computed(() => mappingReadiness.value === "ready");
  const mappingRoute = {
    name: ROUTES.LIBRARY_MANAGEMENT,
    query: { tab: "direct" },
  };

  function retainValidScanSelection() {
    const availableFilesystemSlugs = new Set(
      scannablePlatforms.value.map((platform) => platform.selection_key),
    );
    platformsToScan.value = platformsToScan.value.filter((filesystemSlug) =>
      availableFilesystemSlugs.has(filesystemSlug),
    );
  }

  async function loadMappingReadiness() {
    mappingReadiness.value = "loading";
    try {
      await Promise.all([
        platformsStore.refreshScannablePlatforms(),
        platformsStore.fetchFilesystemPlatforms(),
        platformsStore.allPlatforms.length === 0
          ? platformsStore.fetchPlatforms()
          : Promise.resolve(),
      ]);
      retainValidScanSelection();
      const readiness = await getDirectFolderMappingReadiness(
        platformsStore.allPlatforms,
      );
      mappingReadiness.value = readiness.ready ? "ready" : "blocked";
    } catch {
      mappingReadiness.value = "error";
    }
  }

  // Never-scanned folders are fetched only after the server confirms the
  // canonical PC mapping is active and healthy.
  onMounted(() => {
    void loadMappingReadiness();
  });
  // IDs of platforms whose ScanPlatform panel is currently open.
  const openPlatforms = ref<Set<number>>(new Set());

  function setOpen(platformId: number, open: boolean) {
    const next = new Set(openPlatforms.value);
    if (open) next.add(platformId);
    else next.delete(platformId);
    openPlatforms.value = next;
  }
  const infoDialogOpen = ref(false);
  const liveLogEpoch = ref(0);

  const sortedPlatforms = computed(() =>
    [...scannablePlatforms.value].sort((a, b) =>
      a.display_name.localeCompare(b.display_name),
    ),
  );

  const calculateHashes = computed(
    () => !config.value.SKIP_HASH_CALCULATION || false,
  );

  const {
    storedMetadataSources,
    launchboxRemoteEnabled,
    metadataSources,
    isLaunchboxSelected,
    hashMatchers,
    setHashMatcher,
    isHashMatcherOn,
    generalProviders,
    specificProviders,
    generalAllSelected,
    specificAllSelected,
    effectiveMetadataSources,
  } = useScanProviders(calculateHashes);

  // Auto-expand a platform's panel the moment it starts reporting roms. The
  // panel body only lists ROMs, so firmware alone leaves nothing to show. We
  // track by `id:hasRoms` so the watch fires only on the 0 → 1 transition,
  // not per-ROM.
  const platformsWithRomsKey = computed(() =>
    scanningPlatforms.value
      .map((p) => `${p.id}:${p.roms.length > 0 ? 1 : 0}`)
      .join(","),
  );
  const knownPlatforms = new Set<number>();
  watch(platformsWithRomsKey, () => {
    const next = new Set(openPlatforms.value);
    for (const platform of scanningPlatforms.value) {
      if (platform.roms.length > 0) {
        if (!knownPlatforms.has(platform.id)) next.add(platform.id);
        knownPlatforms.add(platform.id);
      }
    }
    openPlatforms.value = next;
  });

  type ScanType =
    | "new_platforms"
    | "quick"
    | "unmatched"
    | "update"
    | "media"
    | "hashes"
    | "complete";

  const scanOptions: { title: string; subtitle: string; value: ScanType }[] = [
    {
      title: t("scan.new-platforms"),
      subtitle: t("scan.new-platforms-desc"),
      value: "new_platforms",
    },
    {
      title: t("scan.quick-scan"),
      subtitle: t("scan.quick-scan-desc"),
      value: "quick",
    },
    {
      title: t("scan.unmatched-games"),
      subtitle: t("scan.unmatched-games-desc"),
      value: "unmatched",
    },
    {
      title: t("scan.update-metadata"),
      subtitle: t("scan.update-metadata-desc"),
      value: "update",
    },
    {
      title: t("scan.media-only"),
      subtitle: t("scan.media-only-desc"),
      value: "media",
    },
    {
      title: t("scan.hashes"),
      subtitle: t("scan.hashes-desc"),
      value: "hashes",
    },
    {
      title: t("scan.complete-rescan"),
      subtitle: t("scan.complete-rescan-desc"),
      value: "complete",
    },
  ];
  const scanType = ref<ScanType>("quick");

  const canDiscover = computed(
    () => mappingReady.value && !busy.value && canManageScan.value,
  );
  const canStartScan = computed(
    () =>
      canDiscover.value &&
      (scanType.value !== "update" ||
        effectiveMetadataSources.value.length > 0),
  );

  const liveStatusLabel = computed(() => {
    if (snapshot.value) return t("scan.recovery-" + status.value);
    if (scanningPlatforms.value.length > 0) return t("scan.scan-complete");
    return t("scan.live-progress");
  });

  // The paginated operation explorer is the terminal record. Keep the transient
  // socket rows for this page lifetime as well: a Windows folder row owns the
  // safe subfolder picker, which must remain reachable after the operation
  // completes. Navigating away or reloading still clears the transient list.
  const showLivePlatformRows = computed(
    () =>
      scanning.value || !snapshot.value || scanningPlatforms.value.length > 0,
  );

  function scan(subfolder?: SubfolderScanRequest) {
    if (!canDiscover.value || (!subfolder && !canStartScan.value)) return;
    scanningStore.reset();
    scanningPlatforms.value = [];
    liveLogEpoch.value += 1;
    storedMetadataSources.value = metadataSources.value.map((s) => s.value);

    const providers = effectiveMetadataSources.value.map((s) => s.value);
    const hasheousMatcher = hashMatchers.value.find(
      (m) => m.value === "hasheous",
    );
    if (hasheousMatcher && isHashMatcherOn(hasheousMatcher)) {
      providers.push("hasheous");
    }
    const playmatchMatcher = hashMatchers.value.find(
      (m) => m.value === "playmatch",
    );
    const operationId = "library-scan-" + createUuid();
    const selectedScanType = subfolder ? "quick" : scanType.value;
    let scope: OperationScope;
    try {
      scope = subfolder
        ? {
            kind: "filesystem",
            platformFsSlugs: [subfolder.platformFsSlug],
            relativePaths: {
              [subfolder.platformFsSlug]: subfolder.relativePath,
            },
          }
        : selectedScanType === "media"
          ? resolveMediaOnlyScope(
              platformsToScan.value,
              sortedPlatforms.value.map((platform) => ({
                fsSlug: platform.selection_key,
                platformId: platform.id,
              })),
            )
          : platformsToScan.value.length
            ? {
                kind: "filesystem",
                platformFsSlugs: [...platformsToScan.value],
              }
            : { kind: "library" };
    } catch (_error) {
      snackbar.error(t("scan.media-only-existing-platforms"));
      return;
    }
    const request = buildLibraryScanRequest({
      operationId,
      kind:
        selectedScanType === "media"
          ? "media-sync"
          : selectedScanType === "update"
            ? "metadata-refresh"
            : "discovery",
      scope,
      profiles: [],
      uiLocale: locale.value,
      metadataLocale: locale.value,
      providers,
      playmatchEnabled: Boolean(
        playmatchMatcher && isHashMatcherOn(playmatchMatcher),
      ),
      launchboxRemoteEnabled: launchboxRemoteEnabled.value,
      scanType: selectedScanType,
      metadataOnly: selectedScanType === "update",
      mediaOnly: selectedScanType === "media",
      collectionPromotion: subfolder?.collectionPromotion,
      folderInventorySnapshots: subfolder?.folderInventory
        ? {
            [subfolder.folderInventory.mappingId]: {
              run_id: subfolder.folderInventory.runId,
              generation: subfolder.folderInventory.generation,
            },
          }
        : undefined,
    });

    void libraryOperation.start(request).then(() => {
      if (actionError.value) snackbar.error(t("scan.recovery-cause-failed"));
    });
  }

  function scanSubfolder(subfolder: SubfolderScanRequest) {
    scan(subfolder);
  }

  function stopScan() {
    libraryOperation.cancel();
  }

  return {
    actionError,
    canManageScan,
    canStartScan,
    calculateHashes,
    checking,
    disconnected,
    effectiveMetadataSources,
    generalAllSelected,
    generalProviders,
    hashMatchers,
    hasMore,
    infoDialogOpen,
    isHashMatcherOn,
    isLaunchboxSelected,
    launchboxRemoteEnabled,
    libraryOperation,
    liveStatusLabel,
    loadMappingReadiness,
    loadingMore,
    mappingReadiness,
    mappingReady,
    mappingRoute,
    metadataSources,
    liveLogEpoch,
    openPlatforms,
    platformsToScan,
    reconciling,
    scan,
    scanOptions,
    scanStats,
    scanSubfolder,
    scanType,
    scanning,
    scanningPlatforms,
    setHashMatcher,
    setOpen,
    showLivePlatformRows,
    snapshot,
    sortedPlatforms,
    specificAllSelected,
    specificProviders,
    status,
    stopScan,
    t,
    uncertain,
  };
}
