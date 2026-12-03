import { afterEach, describe, expect, it, vi } from "vitest";
import { nextTick, ref } from "vue";
import type { DetailedRomSchema, PcComponentSchema } from "@/__generated__";
import api from "@/v2/data/adapters/legacy/services/api";
import { useGameDownloadDetails } from ".";

vi.mock("@/v2/data/adapters/legacy/services/api", () => ({
  default: { get: vi.fn() },
}));

const get = vi.mocked(api.get);

const verifiedFolderComponent = {
  id: 1,
  relative_path: "Game",
  kind: "folder",
  manifest_members: [],
} satisfies PcComponentSchema;

function gameDetails(
  overrides: Partial<DetailedRomSchema> = {},
): DetailedRomSchema {
  return {
    id: 57,
    components: [],
    ...overrides,
  } as DetailedRomSchema;
}

describe("useGameDownloadDetails", () => {
  afterEach(() => {
    get.mockReset();
    vi.restoreAllMocks();
  });

  it("keeps Game Download available for a preparable source without guessing members", () => {
    const currentRom = ref(
      gameDetails({
        folder_download: {
          state: "preparable",
          source_kind: "folder",
          member_count: 0,
          total_size_bytes: 2_830_000_000,
        },
      }),
    );

    const details = useGameDownloadDetails(currentRom);

    expect(details.hasGameDownload.value).toBe(true);
    expect(details.folderDownload.value?.member_count).toBe(0);
    expect(details.archiveSetsState.value).toBe("idle");
    expect(get).not.toHaveBeenCalled();
  });

  it("loads archive sets for a verified inventory", async () => {
    get.mockResolvedValueOnce({ data: [{ id: 9, name: "Game", members: [] }] });
    const currentRom = ref(
      gameDetails({ components: [verifiedFolderComponent] }),
    );

    const details = useGameDownloadDetails(currentRom);
    await nextTick();
    await nextTick();

    expect(get).toHaveBeenCalledWith("/roms/57/download-archive-sets");
    expect(details.archiveSets.value).toEqual([
      { id: 9, name: "Game", members: [] },
    ]);
    expect(details.archiveSetsState.value).toBe("ready");
  });

  it("keeps the existing download controls safe when archive-set loading fails", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    get.mockRejectedValueOnce(new Error("offline"));
    const currentRom = ref(
      gameDetails({ components: [verifiedFolderComponent] }),
    );

    const details = useGameDownloadDetails(currentRom);
    await nextTick();
    await nextTick();

    expect(details.hasGameDownload.value).toBe(true);
    expect(details.archiveSets.value).toEqual([]);
    expect(details.archiveSetsState.value).toBe("error");
  });
});
