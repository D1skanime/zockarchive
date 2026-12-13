import { describe, expect, it, vi } from "vitest";
import { computed, ref } from "vue";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { useGameDetailsOverviewData } from "./useGameDetailsOverviewData";

vi.mock("@/v2/composables/useLocalDlcOverviewCandidates", () => ({
  useLocalDlcOverviewCandidates: () => ({
    localDlcCandidates: computed(() => []),
    localExpansionCandidates: computed(() => []),
  }),
}));
vi.mock("@/v2/composables/useVisibleSimilarGames", () => ({
  useVisibleSimilarGames: () => ({ visibleGames: computed(() => []) }),
}));

function overviewData(rom: DetailedRom | null) {
  const currentRom = ref(rom);
  return useGameDetailsOverviewData({
    currentRom,
    locale: ref("de-DE"),
    t: ((key: string) => key) as never,
    isPcRom: computed(() => false),
    routeRom: computed(() => "43"),
  });
}

describe("useGameDetailsOverviewData", () => {
  it("keeps provider collections in game information directly after game modes", () => {
    const data = overviewData({
      id: 43,
      metadatum: {
        collections: ["Season Collection"],
        franchises: ["Diablo"],
        company_roles: [],
        game_modes: ["Single player", "Co-op"],
        genre_options: [],
        theme_options: [],
      },
    } as unknown as DetailedRom);

    expect(data.gameModes.value).toEqual(["Single player", "Co-op"]);
    expect(data.overviewSections.value).toContainEqual({
      group: "game-information",
      label: "rom.collections",
      items: [{ label: "Season Collection" }],
      filter: "collections",
    });
    expect(data.overviewSections.value).toContainEqual({
      group: "development-and-world",
      label: "rom.franchises",
      items: [{ label: "Diablo" }],
      filter: "franchises",
    });
  });

  it("keeps missing collection metadata empty without synthesizing a section value", () => {
    const data = overviewData({
      id: 43,
      metadatum: {
        collections: [],
        franchises: ["Elden Ring"],
        company_roles: [],
        game_modes: [],
        genre_options: [],
        theme_options: [],
      },
    } as unknown as DetailedRom);

    const collections = data.overviewSections.value.find(
      (section) => section.filter === "collections",
    );

    expect(collections).toMatchObject({
      group: "game-information",
      items: [],
    });
  });

  it("keeps provider and personal collections on their distinct data paths", () => {
    const data = overviewData({
      id: 43,
      metadatum: {
        collections: ["Season Collection"],
        franchises: [],
        company_roles: [],
        game_modes: ["Co-op"],
        genre_options: [],
        theme_options: [],
      },
      user_collections: [
        {
          id: 7,
          name: "Meine ZA-Sammlung",
        },
      ],
    } as unknown as DetailedRom);

    const providerCollections = data.overviewSections.value.find(
      (section) => section.filter === "collections",
    );

    expect(providerCollections).toMatchObject({
      group: "game-information",
      items: [{ label: "Season Collection" }],
    });
    expect(data.userCollections.value).toEqual([
      expect.objectContaining({ id: 7, name: "Meine ZA-Sammlung" }),
    ]);
    expect(providerCollections?.items).not.toContainEqual(
      expect.objectContaining({ label: "Meine ZA-Sammlung" }),
    );
  });
});
