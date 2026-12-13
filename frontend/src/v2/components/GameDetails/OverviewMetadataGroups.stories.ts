import type { Meta, StoryObj } from "@storybook/vue3-vite";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import OverviewMetadataGroups from "./OverviewMetadataGroups.vue";

const rom = {
  id: 25,
  platform_id: 4,
  metadatum: {
    pc_release_date: 1714521600,
    age_ratings: [],
  },
} as unknown as DetailedRom;

const meta: Meta<typeof OverviewMetadataGroups> = {
  title: "Im Einsatz/Spieldetails/Übersichtsmetadaten",
  component: OverviewMetadataGroups,
  parameters: compositionParameters(
    "components/GameDetails/OverviewMetadataGroups.stories.ts",
  ),
};

export default meta;
type Story = StoryObj<typeof meta>;

export const KlarGegliedert: Story = {
  name: "Klar gegliedert",
  parameters: {
    docs: {
      description: {
        story:
          "Die Übersicht zeigt Spielinformationen, Genre und Themen sowie Unternehmen und Franchises nebeneinander. Provider-Sammlungen bleiben direkt bei den Spielinformationen.",
      },
    },
  },
  render: () => ({
    components: { OverviewMetadataGroups },
    setup: () => ({
      rom,
      sections: [
        {
          group: "game-information" as const,
          label: "Sammlungen",
          items: [{ label: "Season Collection" }],
          filter: "collections" as const,
        },
        {
          group: "genre-and-themes" as const,
          label: "Genres",
          items: [{ label: "Action" }, { label: "Role-playing (RPG)" }],
          filter: "genres" as const,
        },
        {
          group: "genre-and-themes" as const,
          label: "Themen",
          items: [{ label: "Fantasy" }],
          filter: "themes" as const,
        },
        {
          group: "development-and-world" as const,
          label: "Entwickler",
          items: [{ label: "Blizzard Entertainment" }],
        },
        {
          group: "development-and-world" as const,
          label: "Franchises",
          items: [{ label: "Diablo" }],
          filter: "franchises" as const,
        },
      ],
    }),
    template: `
      <div style="max-width:1280px; padding:24px">
        <OverviewMetadataGroups
          :rom="rom"
          :sections="sections"
          revision="1.0"
          last-played="Heute"
          player-count="1-4"
          :game-modes="['Single player', 'Co-op']"
          :user-collections="[]"
        />
      </div>
    `,
  }),
};
