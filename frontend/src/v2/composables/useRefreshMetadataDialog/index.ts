// Coordinates the refresh dialog's persisted provider choices and its scoped
// library operations while leaving presentation in RefreshMetadataDialog.
import { useLocalStorage } from "@vueuse/core";
import type { Emitter } from "mitt";
import { storeToRefs } from "pinia";
import { computed, inject, onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { Events } from "@/types/emitter";
import { useLibraryOperation } from "@/v2/composables/useLibraryOperation";
import { useRefreshMetadataDialogMedia } from "@/v2/composables/useRefreshMetadataDialogMedia";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import storeConfig from "@/v2/data/adapters/legacy/stores/config";
import storeHeartbeat, {
  type MetadataOption,
} from "@/v2/data/adapters/legacy/stores/heartbeat";
import storeRoms, {
  type SimpleRom,
} from "@/v2/data/adapters/legacy/stores/roms";
import { buildLibraryScanRequest } from "@/v2/data/operations";

const HASH_MATCHER_KEYS = ["hasheous", "playmatch"] as const;
const GENERAL_PROVIDER_KEYS = new Set([
  "igdb",
  "steam",
  "ss",
  "moby",
  "launchbox",
  "flashpoint",
  "gamelist",
  "libretro",
]);
const SPECIFIC_PROVIDER_KEYS = new Set(["ra", "sgdb", "hltb"]);

type ScanType = "update" | "media" | "hashes" | "complete";

interface HashMatcher {
  value: "hasheous" | "playmatch";
  name: string;
  logo: string;
  blockedReason: string | null;
  switchEnabled: boolean;
}

interface ScanOption {
  title: string;
  subtitle: string;
  value: ScanType;
  disabled?: string;
}

/** Owns the scan dialog state shared by regular and single-ROM media refreshes. */
export function useRefreshMetadataDialog() {
  const { t, locale } = useI18n();
  const emitter = inject<Emitter<Events>>("emitter");
  const snackbar = useSnackbar();
  const romsStore = storeRoms();
  const heartbeat = storeHeartbeat();
  const libraryOperation = useLibraryOperation();
  const { config } = storeToRefs(storeConfig());
  const show = ref(false);
  const roms = ref<SimpleRom[]>([]);
  const metadataSources = ref<MetadataOption[]>([]);
  const scanType = ref<ScanType>("update");
  const storedMetadataSources = useLocalStorage(
    "scan.metadataSources",
    [] as string[],
  );
  const launchboxRemoteEnabled = useLocalStorage(
    "scan.launchboxRemoteEnabled",
    true,
  );
  const hasheousEnabled = useLocalStorage("scan.hasheousEnabled", true);
  const playmatchEnabled = useLocalStorage("scan.playmatchEnabled", true);
  const calculateHashes = computed(() => !config.value.SKIP_HASH_CALCULATION);
  const isBulk = computed(() => roms.value.length > 1);
  const singleRom = computed<SimpleRom | null>(() =>
    roms.value.length === 1 ? roms.value[0] : null,
  );
  const singleRomCover = computed(
    () =>
      singleRom.value?.path_cover_small ?? singleRom.value?.url_cover ?? null,
  );
  const singleRomTitle = computed(() => {
    const rom = singleRom.value;
    return rom ? (rom.name ?? rom.fs_name) : "";
  });
  const metadataOptions = computed(() =>
    heartbeat
      .getMetadataOptionsByPriority()
      .filter(
        (option) =>
          !(HASH_MATCHER_KEYS as readonly string[]).includes(option.value),
      )
      .map((option) => {
        const disabled =
          !calculateHashes.value && option.value === "ra"
            ? t("scan.requires-hashes", { source: option.name })
            : option.disabled;
        return {
          ...option,
          name: option.value === "igdb" ? "IGDB" : option.name,
          disabled,
        };
      }),
  );
  const generalProviders = computed<MetadataOption[]>(() =>
    metadataOptions.value.filter((option) =>
      GENERAL_PROVIDER_KEYS.has(option.value),
    ),
  );
  const specificProviders = computed<MetadataOption[]>(() =>
    metadataOptions.value.filter((option) =>
      SPECIFIC_PROVIDER_KEYS.has(option.value),
    ),
  );
  const isLaunchboxSelected = computed(() =>
    metadataSources.value.some((source) => source.value === "launchbox"),
  );

  watch(
    [metadataOptions, storedMetadataSources],
    ([options, storedSources]) => {
      const storedSelection = options.filter(
        (option) => storedSources.includes(option.value) && !option.disabled,
      );
      metadataSources.value =
        storedSelection.length > 0
          ? storedSelection
          : heartbeat
              .getEnabledMetadataOptions()
              .filter(
                (option) =>
                  !(HASH_MATCHER_KEYS as readonly string[]).includes(
                    option.value,
                  ),
              );
    },
    { immediate: true },
  );

  const hasGroupSelection = (keys: Set<string>) =>
    metadataSources.value.some((source) => keys.has(source.value));
  const generalAllSelected = ref(!hasGroupSelection(GENERAL_PROVIDER_KEYS));
  const specificAllSelected = ref(!hasGroupSelection(SPECIFIC_PROVIDER_KEYS));
  const effectiveMetadataSources = computed<MetadataOption[]>(() => [
    ...(generalAllSelected.value
      ? generalProviders.value.filter((option) => !option.disabled)
      : metadataSources.value.filter((source) =>
          GENERAL_PROVIDER_KEYS.has(source.value),
        )),
    ...(specificAllSelected.value
      ? specificProviders.value.filter((option) => !option.disabled)
      : metadataSources.value.filter((source) =>
          SPECIFIC_PROVIDER_KEYS.has(source.value),
        )),
  ]);
  const hashMatchers = computed<HashMatcher[]>(() => {
    const sources = heartbeat.value.METADATA_SOURCES;
    const igdbSelected = metadataSources.value.some(
      (source) => source.value === "igdb",
    );
    const noHashes = !calculateHashes.value;
    const hasheousAdmin = Boolean(sources?.HASHEOUS_API_ENABLED);
    const playmatchAdmin = Boolean(sources?.PLAYMATCH_API_ENABLED);

    return [
      {
        value: "hasheous",
        name: "Hasheous",
        logo: "/assets/scrappers/hasheous.png",
        blockedReason: !hasheousAdmin
          ? t("scan.disabled-by-admin")
          : noHashes
            ? t("scan.requires-hashes", { source: "Hasheous" })
            : null,
        switchEnabled: hasheousAdmin && !noHashes,
      },
      {
        value: "playmatch",
        name: "Playmatch",
        logo: "/assets/scrappers/playmatch.png",
        blockedReason: !playmatchAdmin
          ? t("scan.disabled-by-admin")
          : noHashes
            ? t("scan.requires-hashes", { source: "Playmatch" })
            : !igdbSelected
              ? t("scan.playmatch-requires-igdb")
              : null,
        switchEnabled: playmatchAdmin && !noHashes && igdbSelected,
      },
    ];
  });
  const setHashMatcher = (value: HashMatcher["value"], next: boolean) => {
    if (value === "hasheous") hasheousEnabled.value = next;
    else playmatchEnabled.value = next;
  };
  const isHashMatcherOn = (matcher: HashMatcher) => {
    if (!matcher.switchEnabled) return false;
    return matcher.value === "hasheous"
      ? hasheousEnabled.value
      : playmatchEnabled.value;
  };
  const scanOptions = computed<ScanOption[]>(() => [
    {
      title: t("scan.update-metadata"),
      subtitle: isBulk.value
        ? t("rom.refresh-update-desc-bulk")
        : t("rom.refresh-update-desc"),
      value: "update",
    },
    {
      title: t("scan.media-only"),
      subtitle: t("scan.media-only-desc"),
      value: "media",
    },
    {
      title: t("scan.hashes"),
      subtitle: isBulk.value
        ? t("rom.refresh-hashes-desc-bulk")
        : t("rom.refresh-hashes-desc"),
      value: "hashes",
      disabled: calculateHashes.value
        ? undefined
        : t("scan.hash-calculation-disabled"),
    },
    {
      title: t("scan.complete-rescan"),
      subtitle: t("rom.refresh-complete-desc"),
      value: "complete",
    },
  ]);
  const scanActionLabel = () =>
    scanType.value === "media"
      ? t("scan.media-only")
      : t("rom.refresh-metadata");

  watch(scanOptions, (options) => {
    if (options.find((option) => option.value === scanType.value)?.disabled) {
      scanType.value = "update";
    }
  });

  const closeDialog = () => {
    show.value = false;
    roms.value = [];
  };
  const startScanOperation = async (selectedRoms: SimpleRom[]) => {
    storedMetadataSources.value = metadataSources.value.map(
      (source) => source.value,
    );
    const byPlatform = new Map<number, number[]>();
    for (const rom of selectedRoms) {
      const romIds = byPlatform.get(rom.platform_id) ?? [];
      romIds.push(rom.id);
      byPlatform.set(rom.platform_id, romIds);
    }
    if (selectedRoms.length > 1) {
      snackbar.info(
        t("rom.refresh-metadata-bulk", { n: selectedRoms.length }),
        {
          icon: "mdi-loading mdi-spin",
        },
      );
    } else {
      const rom = selectedRoms[0];
      snackbar.info(
        t("rom.refreshing-metadata", { name: rom.name ?? rom.fs_name }),
        {
          icon: "mdi-loading mdi-spin",
        },
      );
    }
    const providers = effectiveMetadataSources.value.map(
      (source) => source.value,
    );
    const hasheousMatcher = hashMatchers.value.find(
      (matcher) => matcher.value === "hasheous",
    );
    if (hasheousMatcher && isHashMatcherOn(hasheousMatcher)) {
      providers.push("hasheous");
    }
    const playmatchMatcher = hashMatchers.value.find(
      (matcher) => matcher.value === "playmatch",
    );
    const playmatchEnabled = playmatchMatcher
      ? isHashMatcherOn(playmatchMatcher)
      : false;
    const operationBase = `rom-refresh-${String(Date.now())}`;
    const operations = await Promise.all(
      [...byPlatform].map(([platformId, romIds]) =>
        libraryOperation.start(
          buildLibraryScanRequest({
            operationId: `${operationBase}-${String(platformId)}`,
            kind: "metadata-refresh",
            scope: { kind: "rom", romIds },
            profiles: [
              {
                rootId: "library",
                mappingId: platformId,
                mappingRevision: 0,
                layout: "classic-rom",
                itemKind: "game",
                platformId,
              },
            ],
            uiLocale: locale.value,
            metadataLocale: locale.value,
            providers,
            playmatchEnabled,
            launchboxRemoteEnabled: launchboxRemoteEnabled.value,
            scanType: scanType.value,
            metadataOnly: scanType.value === "update",
            mediaOnly: scanType.value === "media",
          }),
        ),
      ),
    );
    return operations[0];
  };
  const {
    lastOutcome: singleRomMediaOutcome,
    lastOutcomeType: singleRomMediaOutcomeType,
    lastFailure: singleRomMediaFailure,
    refreshingMedia,
    refresh: refreshSingleRomMedia,
  } = useRefreshMetadataDialogMedia({
    startOperation: (rom) => startScanOperation([rom]),
    waitForTerminal: libraryOperation.waitForTerminal,
    refreshRom: (romId) => romsStore.refreshRom(romId),
    applyCanonicalRom: (rom) => {
      romsStore.update(rom);
      romsStore.currentRom = rom;
    },
    actionError: libraryOperation.actionError,
    translate: (key, values) => (values ? t(key, values) : t(key)),
    notify: snackbar,
  });
  const onScan = async () => {
    if (roms.value.length === 0) return;
    if (scanType.value === "media" && !isBulk.value) {
      await refreshSingleRomMedia(roms.value[0]);
      return;
    }
    void startScanOperation(roms.value);
    closeDialog();
  };
  const openSingle = (rom: SimpleRom) => {
    roms.value = [rom];
    show.value = true;
  };
  const openBulk = (selectedRoms: SimpleRom[]) => {
    roms.value = selectedRoms;
    show.value = true;
  };
  emitter?.on("showRefreshMetadataDialog", openSingle);
  emitter?.on("showRefreshMetadataDialogBulk", openBulk);
  onBeforeUnmount(() => {
    emitter?.off("showRefreshMetadataDialog", openSingle);
    emitter?.off("showRefreshMetadataDialogBulk", openBulk);
    libraryOperation.dispose();
  });

  return {
    calculateHashes,
    closeDialog,
    effectiveMetadataSources,
    generalAllSelected,
    generalProviders,
    hashMatchers,
    isBulk,
    isHashMatcherOn,
    isLaunchboxSelected,
    launchboxRemoteEnabled,
    metadataSources,
    onScan,
    refreshingMedia,
    roms,
    scanActionLabel,
    scanOptions,
    scanType,
    setHashMatcher,
    show,
    singleRom,
    singleRomCover,
    singleRomMediaFailure,
    singleRomMediaOutcome,
    singleRomMediaOutcomeType,
    singleRomTitle,
    specificAllSelected,
    specificProviders,
    t,
  };
}
