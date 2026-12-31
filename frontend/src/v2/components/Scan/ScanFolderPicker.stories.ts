import type { Meta, StoryObj } from "@storybook/vue3-vite";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import ScanFolderPicker from "./ScanFolderPicker.vue";
import { useScanStoryApi } from "./scanStoryFixtures";

const meta = {
  title: "Scan/Zusammengesetzt/ScanFolderPicker",
  component: ScanFolderPicker,
  parameters: compositionParameters(
    "components/Scan/ScanFolderPicker.stories.ts",
  ),
  args: { rootId: 1, mappingPath: "", disabled: false },
  decorators: [
    (story, context) => ({
      components: { story },
      setup() {
        useScanStoryApi(
          context.parameters.folderPickerError ? "error" : "normal",
        );
      },
      template: "<story />",
    }),
  ],
} satisfies Meta<typeof ScanFolderPicker>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Normal: Story = {};
export const Empty: Story = { args: { mappingPath: "Empty" } };
export const Long: Story = { args: { mappingPath: "Invented ".repeat(25) } };
export const Disabled: Story = { args: { disabled: true } };

export const Error: Story = { parameters: { folderPickerError: true } };
export const Mobile: Story = {
  parameters: { viewport: { defaultViewport: "mobile1" } },
};
