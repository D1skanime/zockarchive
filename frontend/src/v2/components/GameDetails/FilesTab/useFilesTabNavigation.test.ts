import { beforeEach, describe, expect, it, vi } from "vitest";
import { computed, ref } from "vue";
import type { DetailedRomSchema, RomFileSchema } from "@/__generated__";
import { useFilesTabNavigation } from "./useFilesTabNavigation";

const setFileDownloadCategory = vi.hoisted(() => vi.fn());

vi.mock("@/v2/data/adapters/legacy/services/api/rom", () => ({
  default: { setFileDownloadCategory },
}));

const guide = {
  id: 172,
  file_name: "Operator_Guide.pdf",
  full_path: "windows/ZA-UAT/Manual/Operator_Guide.pdf",
  category: "manual",
} as RomFileSchema;
const rom = ref({
  id: 7073,
  fs_name: "ZA-UAT",
  full_path: "windows/ZA-UAT",
  files: [guide],
  components: [
    {
      id: 1,
      manifest_members: [
        {
          id: 1,
          relative_path: "Manual/Operator_Guide.pdf",
          download_category: "unassigned",
        },
      ],
    },
  ],
} as DetailedRomSchema);
const replace = vi.fn();
const refresh = vi.fn();
const snackbar = { error: vi.fn() };

function navigation() {
  return useFilesTabNavigation({
    rom,
    refresh,
    route: { path: "/rom/7073", query: {} } as never,
    router: { replace } as never,
    folderMeta: computed(() => ({
      manual: { label: "rom.manual", icon: "manual" },
      unassigned: {
        label: "rom.download-group-unassigned",
        icon: "unassigned",
      },
    })),
    canEdit: ref(true),
    t: (key) => key,
    snackbar,
  });
}

describe("useFilesTabNavigation manual override lifecycle", () => {
  beforeEach(() => {
    setFileDownloadCategory.mockReset();
    setFileDownloadCategory.mockResolvedValue(undefined);
    refresh.mockReset();
    refresh.mockResolvedValue(true);
    replace.mockReset();
    snackbar.error.mockReset();
  });

  it("keeps an explicit unassigned override out of Manual and exposes reassignment", () => {
    const controls = navigation();

    expect(controls.effectiveCategory(guide)).toBe("unassigned");
    expect(controls.subtabDefs.value).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          id: "@category:unassigned",
          label: "rom.download-group-unassigned",
          count: 1,
        }),
      ]),
    );
    expect(controls.canMarkManual(guide)).toBe(true);
  });

  it("sends the exact manual assignment then refreshes the detail projection", async () => {
    const controls = navigation();

    await controls.markManual(guide);

    expect(setFileDownloadCategory).toHaveBeenCalledWith({
      romId: 7073,
      fileId: 172,
      category: "manual",
    });
    expect(refresh).toHaveBeenCalledOnce();
    expect(snackbar.error).not.toHaveBeenCalled();
    expect(controls.markingManualFileId.value).toBeNull();
  });

  it("reports assignment failures and releases the handler state for retry", async () => {
    setFileDownloadCategory.mockRejectedValueOnce(new Error("offline"));
    const controls = navigation();

    await controls.markManual(guide);

    expect(refresh).not.toHaveBeenCalled();
    expect(snackbar.error).toHaveBeenCalledWith(
      "rom.manual-assignment-failed",
      { icon: "mdi-close-circle" },
    );
    expect(controls.markingManualFileId.value).toBeNull();
  });
});
