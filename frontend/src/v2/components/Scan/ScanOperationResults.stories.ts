import type { Meta, StoryObj } from "@storybook/vue3-vite";
import type { ScanOperationSnapshot } from "@/v2/data/contracts";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import ScanOperationResults from "./ScanOperationResults.vue";

const meta = {
  title: "Scan/Zusammengesetzt/ScanOperationResults",
  component: ScanOperationResults,
  parameters: compositionParameters(
    "components/Scan/ScanOperationResults.stories.ts",
  ),
  args: { snapshot: null, canManage: true },
} satisfies Meta<typeof ScanOperationResults>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Empty: Story = {};
export const HistoricalConflict: Story = {
  args: {
    snapshot: {
      id: "fictional",
      state: "blocked",
      cause_code: "inventory_historical_conflict",
    } as unknown as ScanOperationSnapshot,
  },
};
export const Normal: Story = { args: { canManage: false } };
export const LongMany: Story = { args: { canManage: true } };
export const Error: Story = {
  args: {
    snapshot: {
      id: "fictional",
      state: "failed",
      cause_code: "worker_failed",
    } as unknown as ScanOperationSnapshot,
  },
};
