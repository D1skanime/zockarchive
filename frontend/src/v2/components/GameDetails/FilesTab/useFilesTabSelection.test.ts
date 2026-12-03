import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { computed, nextTick, ref } from "vue";
import type { DetailedRomSchema, RomFileSchema } from "@/__generated__";
import { useFilesTabSelection } from "./useFilesTabSelection";

const downloadRom = vi.hoisted(() => vi.fn());
const getDownloadLink = vi.hoisted(() => vi.fn(() => "/download/selection"));

vi.mock("@/v2/data/adapters/legacy/services/api/rom", () => ({
  default: { downloadRom },
}));
vi.mock("@/utils", () => ({ getDownloadLink }));

const rom = ref({ id: 57 } as DetailedRomSchema);
const files = ref<RomFileSchema[]>([
  { id: 1, file_name: "Disc 1.zip" },
  { id: 2, file_name: "Disc 2.zip" },
] as RomFileSchema[]);
const subTab = ref("all");
const snackbar = { success: vi.fn(), error: vi.fn() };

function selection() {
  return useFilesTabSelection({
    rom,
    filteredFiles: computed(() => files.value),
    subTab,
    t: (key) => key,
    snackbar,
  });
}

describe("useFilesTabSelection", () => {
  beforeEach(() => {
    downloadRom.mockReset();
    getDownloadLink.mockClear();
    snackbar.success.mockReset();
    snackbar.error.mockReset();
    subTab.value = "all";
    vi.stubGlobal("navigator", {
      clipboard: { writeText: vi.fn().mockResolvedValue(undefined) },
    });
  });

  afterEach(() => vi.unstubAllGlobals());

  it("downloads exactly the selected grouped-disc files", async () => {
    const controls = selection();
    controls.toggleFile(files.value[0]);
    controls.toggleFile(files.value[1]);

    await controls.downloadSelected();

    expect(downloadRom).toHaveBeenCalledWith({
      rom: rom.value,
      fileIDs: [1, 2],
    });
  });

  it("does not start a download when the current subtab has no selection", async () => {
    const controls = selection();

    await controls.downloadSelected();

    expect(downloadRom).not.toHaveBeenCalled();
  });

  it("copies the selected file link and reports clipboard failures", async () => {
    const controls = selection();
    controls.toggleVisible();

    await controls.copySelectedLink();

    expect(getDownloadLink).toHaveBeenCalledWith({
      rom: rom.value,
      fileIDs: [1, 2],
    });
    expect(snackbar.success).toHaveBeenCalledWith("rom.download-link-copied", {
      icon: "mdi-check-bold",
    });

    vi.stubGlobal("navigator", {
      clipboard: { writeText: vi.fn().mockRejectedValue(new Error("blocked")) },
    });
    await controls.copySelectedLink();

    expect(snackbar.error).toHaveBeenCalledWith(
      "rom.download-link-copy-failed",
      {
        icon: "mdi-close-circle",
      },
    );
  });

  it("clears a selection when the user changes the file subtab", async () => {
    const controls = selection();
    controls.toggleVisible();
    expect(controls.selectedCount.value).toBe(2);

    subTab.value = "manual";
    await nextTick();

    expect(controls.selectedCount.value).toBe(0);
  });
});
