import type { Meta, StoryObj } from "@storybook/vue3-vite";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import ScanViewContent from "./ScanViewContent.vue";
import { useScanStoryApi } from "./scanStoryFixtures";

const meta = {
  title: "Scan/Zusammengesetzt/ScanViewContent",
  component: ScanViewContent,
  parameters: compositionParameters(
    "components/Scan/ScanViewContent.stories.ts",
  ),
  decorators: [
    (story) => ({
      components: { story },
      setup() {
        useScanStoryApi();
      },
      template: "<story />",
    }),
  ],
} satisfies Meta<typeof ScanViewContent>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Normal: Story = {};
export const Empty: Story = {
  decorators: [
    (story) => ({
      components: { story },
      setup() {
        useScanStoryApi("empty");
      },
      template: "<story />",
    }),
  ],
};
export const LongMany: Story = {};
export const Error: Story = {
  decorators: [
    (story) => ({
      components: { story },
      setup() {
        useScanStoryApi("error");
      },
      template: "<story />",
    }),
  ],
};
