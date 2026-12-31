import type { Meta, StoryObj } from "@storybook/vue3-vite";
import type { ScanOperationSnapshot } from "@/v2/data/contracts";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import OperationStatusPanel from "./OperationStatusPanel.vue";

const meta: Meta<typeof OperationStatusPanel> = {
  title: "Scan/Zusammengesetzt/OperationStatusPanel",
  component: OperationStatusPanel,
  parameters: compositionParameters(
    "components/Scan/OperationStatusPanel.stories.ts",
  ),
  args: {
    checking: false,
    uncertain: false,
    disconnected: false,
    reconciling: false,
    actionError: null,
    status: "blocked",
    canManage: true,
    snapshot: {
      id: "example",
      state: "blocked",
      cause_code: "inventory_historical_conflict",
      scan_stats: {},
      actionable_count: 0,
      actionable_samples: [],
    } as unknown as ScanOperationSnapshot,
  },
};
export default meta;
type Story = StoryObj<typeof meta>;
export const HistoricalConflict: Story = {};
export const Normal: Story = { args: { snapshot: null, status: "idle" } };
export const Error: Story = {
  args: { snapshot: null, status: "failed", actionError: "error" },
};
export const LongMany: Story = {
  args: {
    snapshot: {
      ...(meta.args?.snapshot as ScanOperationSnapshot),
      actionable_count: 100,
    },
  },
};
