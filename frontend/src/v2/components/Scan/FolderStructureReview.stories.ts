import type { Meta, StoryObj } from "@storybook/vue3-vite";
import type { FolderReviewInventory } from "@/__generated__/models/FolderReviewInventory";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import FolderStructureReview from "./FolderStructureReview.vue";

const sample: FolderReviewInventory = {
  run_id: "a".repeat(64),
  generation: 1,
  expires_at: "2030-01-01T00:00:00Z",
  mapping_id: 1,
  mapping_revision: 1,
  scope: "",
  selected_file: null,
  status: "complete",
  complete: true,
  entry_count: 12,
  next_case: null,
  candidates: [],
  candidate_continuation: null,
  pending_reason: "",
  cases: [
    {
      work_id: 1,
      relative_path: "Example collection/Unsorted",
      reason: "possible_multidisc",
      fingerprint: "b".repeat(64),
      entries: 12,
      has_directories: false,
      defer_allowed: true,
      affected_cases: [2, 3],
      affected_cases_truncated: false,
    },
  ],
};
const meta = {
  title: "Scan/Zusammengesetzt/FolderStructureReview",
  component: FolderStructureReview,
  parameters: compositionParameters(
    "components/Scan/FolderStructureReview.stories.ts",
  ),
  args: {
    inventory: sample,
    cases: sample.cases,
    platform: "Game Boy",
    canManage: true,
    loading: false,
    error: null,
    pending: false,
  },
} satisfies Meta<typeof FolderStructureReview>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Normal: Story = {};
export const Empty: Story = {
  args: { inventory: { ...sample, cases: [] }, cases: [] },
};
export const LongMany: Story = {
  args: {
    inventory: { ...sample, complete: false, next_case: 20 },
    cases: Array.from({ length: 8 }, (_, i) => ({
      ...sample.cases[0],
      work_id: i + 1,
      relative_path: `Invented/${"Long folder name ".repeat(12)}${i}`,
    })),
  },
};
export const Error: Story = {
  args: { inventory: null, cases: [], error: "stale" },
};
export const Pending: Story = { args: { pending: true } };
export const Analysing: Story = {
  args: {
    inventory: {
      ...sample,
      status: "pending",
      complete: false,
      entry_count: 2544,
      generation: 11,
      work_phase: "classify",
    },
    cases: [],
  },
};
export const Validating: Story = {
  args: {
    inventory: {
      ...sample,
      complete: false,
      status: "revalidating",
      entry_count: 2544,
      validated_directories: 40,
      validation_directories: 320,
    },
    cases: [],
  },
};
export const Deferred: Story = {
  args: {
    inventory: {
      ...sample,
      pending_reason: "deferred_subtrees_excluded",
      cases: [],
    },
    cases: [],
  },
};
export const Confirmed: Story = {
  args: {
    cases: [
      {
        ...sample.cases[0],
        defer_allowed: false,
        decision: "collection",
        decision_id: 1,
      },
    ],
  },
};

export const MobileLongPath: Story = {
  args: {
    inventory: { ...sample, complete: false },
    cases: [
      {
        ...sample.cases[0],
        relative_path: `Invented/${"LongUnbrokenFolderName".repeat(8)}`,
      },
    ],
  },
  parameters: { viewport: { defaultViewport: "mobile1" } },
};
