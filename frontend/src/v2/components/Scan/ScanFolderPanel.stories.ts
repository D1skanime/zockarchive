import type { Meta, StoryObj } from "@storybook/vue3-vite";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import ScanFolderPanel from "./ScanFolderPanel.vue";
import { storyPlatform, useScanStoryApi } from "./scanStoryFixtures";

const meta = {
  title: "Scan/Zusammengesetzt/ScanFolderPanel",
  component: ScanFolderPanel,
  parameters: compositionParameters(
    "components/Scan/ScanFolderPanel.stories.ts",
  ),
  args: { platform: storyPlatform, disabled: false, scanError: null },
  decorators: [
    (story) => ({
      components: { story },
      setup() {
        useScanStoryApi();
      },
      template: "<story />",
    }),
  ],
} satisfies Meta<typeof ScanFolderPanel>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Normal: Story = {};
export const Empty: Story = { args: { platform: undefined } };
export const LongMany: Story = {
  args: {
    platform: { ...storyPlatform, display_name: "Invented ".repeat(25) },
  },
};
export const Error: Story = { args: { scanError: "inventory-stale" } };
