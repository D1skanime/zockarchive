import type { Meta, StoryObj } from "@storybook/vue3-vite";
import type { RomHLTBMetadata } from "@/__generated__";
import type { SimilarGameLibraryEntry } from "@/v2/composables/useSimilarGameLibraryResolution";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import GameDetailSupportColumn from "./GameDetailSupportColumn.vue";

const rom = {
  id: 25,
  name: "Diablo IV",
  rom_user: { completion: 65, rating: 8, difficulty: 3 },
} as unknown as DetailedRom;

const hltb: RomHLTBMetadata = {
  main_story: 96000,
  main_story_count: 321,
  completionist: 216000,
  completionist_count: 84,
};

const similarGames: SimilarGameLibraryEntry[] = [
  {
    status: "local",
    romId: 31,
    game: {
      id: 9001,
      name: "Synthetisches verwandtes Spiel",
      slug: "synthetisches-verwandtes-spiel",
      type: "game",
      cover_url: "/assets/default/album_cover.jpg",
    },
  },
];

const meta: Meta<typeof GameDetailSupportColumn> = {
  title: "Im Einsatz/Spieldetails/Unterstützungsspalte",
  component: GameDetailSupportColumn,
  parameters: compositionParameters(
    "components/GameDetails/GameDetailSupportColumn.stories.ts",
  ),
  decorators: [
    () => ({
      template:
        '<div style="width:270px; padding:16px; --r-det-support-cover-clearance:0px"><story /></div>',
    }),
  ],
};

export default meta;
type Story = StoryObj<typeof meta>;

function renderSupport(options: {
  hltb?: RomHLTBMetadata | null;
  similar?: SimilarGameLibraryEntry[];
}) {
  return () => ({
    components: { GameDetailSupportColumn },
    setup: () => ({
      rom,
      hltb: options.hltb ?? null,
      similarGames: options.similar ?? [],
    }),
    template:
      '<GameDetailSupportColumn :rom="rom" :hltb="hltb" :similar-games="similarGames" />',
  });
}

export const MitMetrikenUndZusatzdaten: Story = {
  name: "Metriken, Spielzeit und verwandte Spiele",
  render: renderSupport({ hltb, similar: similarGames }),
};

export const OhneOptionaleDaten: Story = {
  name: "Ohne Spielzeit und verwandte Spiele",
  render: renderSupport({}),
};
