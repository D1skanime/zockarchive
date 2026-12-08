// Provider filtering is shared by the dialog's result variants. Keep the
// availability state with the provider contract instead of duplicating it in
// the grid and list renderers.
import { computed, ref, type Ref } from "vue";
import type { PcMatcherCandidate } from "@/v2/data/adapters/legacy/services/api/rom";
import storeHeartbeat from "@/v2/data/adapters/legacy/stores/heartbeat";
import type { MatchSearchRom } from "./types";

export type MatchSourceName =
  | "IGDB"
  | "Steam"
  | "Mobygames"
  | "Screenscraper"
  | "Flashpoint"
  | "Launchbox"
  | "Libretro"
  | "SteamGridDB";

export type MatchSourceFilter = {
  name: MatchSourceName;
  label: string;
  logo: string;
  enabled: boolean;
  active: boolean;
};

export function useMatchRomSourceFilters(
  matchedRoms: Ref<MatchSearchRom[]>,
  pcCandidates: Ref<Map<number, PcMatcherCandidate>>,
) {
  const heartbeat = storeHeartbeat();
  const activeFilters = ref<Record<MatchSourceName, boolean>>({
    IGDB: true,
    Steam: true,
    Mobygames: true,
    Screenscraper: true,
    Flashpoint: true,
    Launchbox: true,
    Libretro: true,
    SteamGridDB: true,
  });

  const sourceFilters = computed<MatchSourceFilter[]>(() => [
    {
      name: "SteamGridDB",
      label: "SteamGridDB",
      logo: "/assets/scrappers/sgdb.png",
      enabled: !!heartbeat.value.METADATA_SOURCES.STEAMGRIDDB_API_ENABLED,
      active: activeFilters.value.SteamGridDB,
    },
    {
      name: "IGDB",
      label: "IGDB",
      logo: "/assets/scrappers/igdb.png",
      enabled: !!heartbeat.value.METADATA_SOURCES.IGDB_API_ENABLED,
      active: activeFilters.value.IGDB,
    },
    {
      name: "Steam",
      label: "Steam",
      logo: "/assets/scrappers/steam.svg",
      enabled: !!heartbeat.value.METADATA_SOURCES.STEAM_API_ENABLED,
      active: activeFilters.value.Steam,
    },
    {
      name: "Mobygames",
      label: "MobyGames",
      logo: "/assets/scrappers/moby.png",
      enabled: !!heartbeat.value.METADATA_SOURCES.MOBY_API_ENABLED,
      active: activeFilters.value.Mobygames,
    },
    {
      name: "Screenscraper",
      label: "Screenscraper",
      logo: "/assets/scrappers/ss.png",
      enabled: !!heartbeat.value.METADATA_SOURCES.SS_API_ENABLED,
      active: activeFilters.value.Screenscraper,
    },
    {
      name: "Launchbox",
      label: "Launchbox",
      logo: "/assets/scrappers/launchbox.png",
      enabled: !!heartbeat.value.METADATA_SOURCES.LAUNCHBOX_API_ENABLED,
      active: activeFilters.value.Launchbox,
    },
    {
      name: "Flashpoint",
      label: "Flashpoint",
      logo: "/assets/scrappers/flashpoint.png",
      enabled: !!heartbeat.value.METADATA_SOURCES.FLASHPOINT_API_ENABLED,
      active: activeFilters.value.Flashpoint,
    },
    {
      name: "Libretro",
      label: "Libretro",
      logo: "/assets/scrappers/libretro.png",
      enabled: !!heartbeat.value.METADATA_SOURCES.LIBRETRO_API_ENABLED,
      active: activeFilters.value.Libretro,
    },
  ]);

  function toggleSourceFilter(name: MatchSourceName) {
    const source = sourceFilters.value.find((filter) => filter.name === name);
    if (source?.enabled) activeFilters.value[name] = !activeFilters.value[name];
  }

  const filteredMatchedRoms = computed(() =>
    matchedRoms.value.filter((rom) => {
      const pcProvider =
        typeof rom.id === "number"
          ? pcCandidates.value.get(rom.id)?.provider
          : null;
      if (pcProvider === "steam") return activeFilters.value.Steam;
      return (
        (rom.igdb_id && activeFilters.value.IGDB) ||
        (rom.steam_id && activeFilters.value.Steam) ||
        (rom.moby_id && activeFilters.value.Mobygames) ||
        (rom.ss_id && activeFilters.value.Screenscraper) ||
        (rom.sgdb_id && activeFilters.value.SteamGridDB) ||
        (rom.flashpoint_id && activeFilters.value.Flashpoint) ||
        (rom.launchbox_id && activeFilters.value.Launchbox) ||
        (rom.libretro_id && activeFilters.value.Libretro)
      );
    }),
  );

  return { filteredMatchedRoms, sourceFilters, toggleSourceFilter };
}
