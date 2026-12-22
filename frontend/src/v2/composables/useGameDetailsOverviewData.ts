import { computed, type ComputedRef, type Ref } from "vue";
import type { Composer } from "vue-i18n";
import type { InfoGridSection } from "@/v2/components/GameDetails/InfoGrid.vue";
import { useLocalDlcOverviewCandidates } from "@/v2/composables/useLocalDlcOverviewCandidates";
import { resolveDescription } from "@/v2/composables/useManualDescription";
import { useVisibleSimilarGames } from "@/v2/composables/useVisibleSimilarGames";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

type OverviewDataOptions = {
  currentRom: Ref<DetailedRom | null>;
  locale: Ref<string>;
  t: Composer["t"];
  isPcRom: ComputedRef<boolean>;
  routeRom: ComputedRef<string | string[] | undefined>;
};

export function useGameDetailsOverviewData({
  currentRom,
  locale,
  t,
  isPcRom,
  routeRom,
}: OverviewDataOptions) {
  const overviewDescription = computed(() => {
    const rom = currentRom.value;
    return resolveDescription({
      manualMetadata: rom?.manual_metadata,
      steamMetadata: rom?.steam_metadata,
      ssMetadata: rom?.ss_metadata,
      igdbSummary: rom?.igdb_id ? rom.summary : null,
      catalogDescription: rom?.catalog_resolution?.description,
      catalogDescriptions: rom?.catalog_resolution?.localized_descriptions,
      locale: locale.value,
      provider: !rom ? null : isPcRom.value ? "steam" : "screenscraper",
    });
  });
  const genres = computed(
    () => currentRom.value?.metadatum?.genre_options ?? [],
  );
  const themes = computed(
    () => currentRom.value?.metadatum?.theme_options ?? [],
  );
  const gameModes = computed(
    () => currentRom.value?.metadatum?.game_modes ?? [],
  );
  const franchises = computed(
    () => currentRom.value?.metadatum?.franchises ?? [],
  );
  const companyRoles = computed(
    () => currentRom.value?.metadatum?.company_roles ?? [],
  );
  const roleItems = (role: string) =>
    companyRoles.value
      .filter((company) => company.roles?.includes(role))
      .map((company) => ({
        id: company.id === null ? undefined : `igdb:${company.id}`,
        label: company.name,
      }));
  const collections = computed(
    () => currentRom.value?.metadatum?.collections ?? [],
  );
  const overviewSections = computed<InfoGridSection[]>(() => [
    {
      group: "genre-and-themes",
      label: t("rom.genres"),
      items: genres.value,
      filter: "genres",
    },
    {
      group: "genre-and-themes",
      label: t("rom.themes"),
      items: themes.value,
      filter: "themes",
    },
    {
      group: "development-and-world",
      label: t("rom.main-developer"),
      items: roleItems("developer"),
    },
    {
      group: "development-and-world",
      label: t("rom.publishers"),
      items: roleItems("publisher"),
    },
    {
      group: "development-and-world",
      label: t("rom.companies"),
      items: roleItems("porting").concat(roleItems("supporting")),
    },
    {
      group: "development-and-world",
      label: t("rom.franchises"),
      items: franchises.value.map((label) => ({ label })),
      filter: "franchises",
    },
    {
      group: "game-information",
      label: t("rom.collections"),
      items: collections.value.map((label) => ({ label })),
      filter: "collections",
    },
  ]);
  const playerCount = computed<string | null>(() => {
    const value = currentRom.value?.metadatum?.player_count;
    return value ? value.trim() : null;
  });
  const userCollections = computed(
    () => currentRom.value?.user_collections ?? [],
  );
  const lastPlayed = computed(() => {
    const timestamp = currentRom.value?.rom_user?.last_played;
    return timestamp ? new Date(timestamp).toLocaleString() : null;
  });
  const selectedOverviewScreenshots = computed(() => {
    const rom = currentRom.value;
    if (!rom) return [];
    const mediaById = new Map(
      (rom.owned_media ?? []).map((item) => [item.id, item]),
    );
    return (rom.owned_media_placements ?? [])
      .filter((placement) => placement.surface === "overview")
      .toSorted((a, b) => a.position - b.position)
      .flatMap((placement) => {
        const media = mediaById.get(placement.media_id);
        return media?.role === "screenshot" && media.owned_path
          ? [`/api/roms/${rom.id}/media/${media.id}/content`]
          : [];
      });
  });
  const igdb = computed(() => currentRom.value?.igdb_metadata ?? null);
  const { visibleGames: visibleSimilarGames } = useVisibleSimilarGames({
    currentRom,
    routeRom,
  });
  const remakes = computed(() => igdb.value?.remakes ?? []);
  const remasters = computed(() => igdb.value?.remasters ?? []);
  const expansions = computed(() => igdb.value?.expansions ?? []);
  const dlcs = computed(() => igdb.value?.dlcs ?? []);
  const { localDlcCandidates, localExpansionCandidates } =
    useLocalDlcOverviewCandidates(currentRom);

  return {
    dlcs,
    expansions,
    gameModes,
    lastPlayed,
    localDlcCandidates,
    localExpansionCandidates,
    overviewDescription,
    overviewSections,
    playerCount,
    remakes,
    remasters,
    selectedOverviewScreenshots,
    userCollections,
    visibleSimilarGames,
  };
}
