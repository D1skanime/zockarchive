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
    (story, context) => ({
      components: { story },
      setup() {
        useScanStoryApi(context.parameters.scanFixture ?? "normal");
      },
      template: "<story />",
    }),
  ],
} satisfies Meta<typeof ScanViewContent>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Normal: Story = {};
export const Empty: Story = {
  parameters: { scanFixture: "empty" },
};
export const LongMany: Story = { parameters: { scanFixture: "longMany" } };
export const Error: Story = {
  parameters: { scanFixture: "error" },
};
