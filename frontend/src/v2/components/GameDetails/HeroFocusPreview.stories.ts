import type { Meta, StoryObj } from "@storybook/vue3-vite";
import { ref } from "vue";
import type { RomOwnedMediaSchema } from "@/__generated__";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import HeroFocusPreview from "./HeroFocusPreview.vue";

const imageHero = {
  id: 1798,
  display_label: "Breites Heldenbild",
  role: "hero",
  state: "active",
  mime_type: "image/webp",
  focus_x: 50,
  focus_y: 30,
} as RomOwnedMediaSchema;

const videoHero = {
  ...imageHero,
  id: 1799,
  display_label: "Animiertes Heldenbild",
  mime_type: "video/webm",
  focus_x: 10,
  focus_y: 10,
} as RomOwnedMediaSchema;

const meta: Meta<typeof HeroFocusPreview> = {
  title: "Im Einsatz/Spieldetails/Heldenbild-Fokus",
  component: HeroFocusPreview,
  parameters: compositionParameters(
    "components/GameDetails/HeroFocusPreview.stories.ts",
  ),
  decorators: [
    () => ({
      template:
        '<div style="width:min(720px, calc(100vw - 32px)); padding:16px"><story /></div>',
    }),
  ],
};

export default meta;
type Story = StoryObj<typeof meta>;

function renderPreview(
  medium: RomOwnedMediaSchema,
  options: { canManage?: boolean; saving?: boolean } = {},
) {
  return () => ({
    components: { HeroFocusPreview },
    setup: () => ({
      medium: ref(medium),
      canManage: options.canManage ?? true,
      saving: options.saving ?? false,
      url: "/assets/default/album_cover.jpg",
    }),
    template:
      '<HeroFocusPreview :medium="medium" :url="url" :can-manage="canManage" :saving="saving" />',
  });
}

export const GespeicherterFokus: Story = {
  name: "Gespeicherter Fokus mit sichtbarer Markierung",
  render: renderPreview(imageHero),
};

export const VollbildAchseInaktiv: Story = {
  name: "Enthält ein Bild mit inaktiver Fokusachse",
  render: renderPreview({ ...imageHero, focus_x: null, focus_y: null }),
};

export const WirdGespeichert: Story = {
  name: "Während Speichern gesperrt",
  render: renderPreview(imageHero, { saving: true }),
};

export const Video: Story = {
  name: "WebM-Heldenbild",
  render: renderPreview(videoHero),
};

export const OhneBearbeitungsrecht: Story = {
  name: "Ohne Bearbeitungsrecht ausgeblendet",
  render: renderPreview(imageHero, { canManage: false }),
};
