import type { Meta, StoryObj } from "@storybook/vue3-vite";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import MatchRomProviderWarning from "./MatchRomProviderWarning.vue";

const meta: Meta<typeof MatchRomProviderWarning> = {
  title: "Im Einsatz/Manuelle Zuordnung/Anbieterhinweise",
  component: MatchRomProviderWarning,
  parameters: compositionParameters(
    "components/MatchRom/MatchRomProviderWarning.stories.ts",
  ),
};

export default meta;
type Story = StoryObj<typeof meta>;

export const Teilausfall: Story = {
  args: { providerHeader: "ss" },
};
