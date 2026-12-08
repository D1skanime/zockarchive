import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";
import type { MatchSearchRom } from "./types";
import { useMatchRomSourceFilters } from "./useMatchRomSourceFilters";

const heartbeat = ref({
  METADATA_SOURCES: {
    IGDB_API_ENABLED: true,
    STEAM_API_ENABLED: true,
    MOBY_API_ENABLED: true,
    SS_API_ENABLED: true,
    LAUNCHBOX_API_ENABLED: true,
    FLASHPOINT_API_ENABLED: true,
    LIBRETRO_API_ENABLED: true,
    STEAMGRIDDB_API_ENABLED: true,
  },
});

vi.mock("@/v2/data/adapters/legacy/stores/heartbeat", () => ({
  default: () => heartbeat,
}));

function candidate(overrides: Partial<MatchSearchRom> = {}): MatchSearchRom {
  return {
    name: "SteamGridDB-only match",
    platform_id: 1,
    is_unidentified: false,
    is_identified: true,
    sgdb_id: 37584,
    ...overrides,
  };
}

describe("useMatchRomSourceFilters", () => {
  beforeEach(() => {
    heartbeat.value.METADATA_SOURCES.STEAMGRIDDB_API_ENABLED = true;
  });

  it("keeps a standalone SteamGridDB candidate visible and filters it deliberately", () => {
    const matchedRoms = ref([candidate()]);
    const { filteredMatchedRoms, sourceFilters, toggleSourceFilter } =
      useMatchRomSourceFilters(matchedRoms, ref(new Map()));

    expect(
      sourceFilters.value.find((filter) => filter.name === "SteamGridDB"),
    ).toMatchObject({ enabled: true, active: true });
    expect(filteredMatchedRoms.value).toEqual([candidate()]);

    toggleSourceFilter("SteamGridDB");
    expect(filteredMatchedRoms.value).toEqual([]);

    toggleSourceFilter("SteamGridDB");
    expect(filteredMatchedRoms.value).toEqual([candidate()]);
  });

  it("does not toggle SteamGridDB when the provider is unavailable", () => {
    heartbeat.value.METADATA_SOURCES.STEAMGRIDDB_API_ENABLED = false;
    const { filteredMatchedRoms, sourceFilters, toggleSourceFilter } =
      useMatchRomSourceFilters(ref([candidate()]), ref(new Map()));

    toggleSourceFilter("SteamGridDB");

    expect(
      sourceFilters.value.find((filter) => filter.name === "SteamGridDB"),
    ).toMatchObject({ enabled: false, active: true });
    expect(filteredMatchedRoms.value).toEqual([candidate()]);
  });
});
