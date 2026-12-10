import type { Meta, StoryObj } from "@storybook/vue3-vite";
import type { ZATabNavItem } from "@v2/lib";
import { ref } from "vue";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import GameDetailTabRow from "./GameDetailTabRow.vue";

const items: ZATabNavItem[] = [
  { id: "overview", label: "Übersicht" },
  { id: "downloads", label: "Game Download" },
  { id: "media", label: "Media" },
  { id: "files", label: "Dateien" },
];

const meta: Meta<typeof GameDetailTabRow> = {
  title: "Im Einsatz/Spieldetails/Reiterzeile",
  component: GameDetailTabRow,
  parameters: compositionParameters(
    "components/GameDetails/GameDetailTabRow.stories.ts",
  ),
  decorators: [
    () => ({
      template:
        '<div style="width:min(960px, calc(100vw - 32px)); padding:16px"><story /></div>',
    }),
  ],
};

export default meta;
type Story = StoryObj<typeof meta>;

function renderTabRow(tabItems: ZATabNavItem[]) {
  return () => ({
    components: { GameDetailTabRow },
    setup: () => ({ current: ref(tabItems[0]?.id ?? "overview"), tabItems }),
    template:
      '<GameDetailTabRow v-model="current" :items="tabItems" :rom-id="24" :platform-id="1" />',
  });
}

export const RechteInhaltsSpalte: Story = {
  name: "Reiter und Nachbarn in der rechten Inhalts-Spalte",
  render: renderTabRow(items),
};

export const KompakteReiter: Story = {
  name: "Kompakte Reiterauswahl",
  render: renderTabRow(items.slice(0, 3)),
};

export const UeberlaufendeReiter: Story = {
  name: "Erreichbare Reiter bei engem Rahmen",
  decorators: [
    () => ({
      template: '<div style="width:360px; padding:16px"><story /></div>',
    }),
  ],
  render: renderTabRow([
    ...items,
    { id: "achievements", label: "Erfolge" },
    { id: "saves", label: "Spielstände" },
    { id: "manual", label: "Handbuch" },
    { id: "metadata", label: "Metadaten" },
  ]),
};
