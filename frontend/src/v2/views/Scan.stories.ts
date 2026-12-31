import type { Meta, StoryObj } from "@storybook/vue3-vite";
import { useScanStoryApi } from "@/v2/components/Scan/scanStoryFixtures";
import Scan from "./Scan.vue";

const meta = {
  title: "Im Einsatz/Scan/Seite",
  component: Scan,
  parameters: { layout: "fullscreen" },
  decorators: [
    (story) => ({
      components: { story },
      setup() {
        useScanStoryApi();
      },
      template: "<story />",
    }),
  ],
} satisfies Meta<typeof Scan>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Desktop: Story = {
  parameters: { viewport: { defaultViewport: "desktop" } },
};
export const Tablet: Story = {
  parameters: { viewport: { defaultViewport: "tablet" } },
};
export const Mobile: Story = {
  parameters: { viewport: { defaultViewport: "mobile1" } },
};
