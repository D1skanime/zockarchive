import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent, ref } from "vue";
import type { RomOwnedMediaSchema } from "@/__generated__";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { useArtworkMedia } from "./useArtworkMedia";

const mocks = vi.hoisted(() => ({
  confirm: vi.fn(),
  error: vi.fn(),
  deleteOwnedMedia: vi.fn(),
  refreshOwnedMedia: vi.fn(),
  removeOwnedMediaPlacement: vi.fn(),
  setOwnedMediaPlacement: vi.fn(),
  success: vi.fn(),
  translate: vi.fn((key: string) => key),
  uploadOwnedMedia: vi.fn(),
  warning: vi.fn(),
}));

vi.mock("axios", () => ({
  default: {
    isAxiosError: (error: unknown) =>
      Boolean((error as { axios?: boolean })?.axios),
  },
  isAxiosError: (error: unknown) =>
    Boolean((error as { axios?: boolean })?.axios),
}));
vi.mock("vue-i18n", () => ({ useI18n: () => ({ t: mocks.translate }) }));
vi.mock("@/v2/composables/useConfirm", () => ({
  useConfirm: () => mocks.confirm,
}));
vi.mock("@/v2/composables/useSnackbar", () => ({ useSnackbar: () => mocks }));
vi.mock("@/v2/data/adapters/legacy/services/api/rom", () => ({
  default: mocks,
}));

function artwork(
  placements: RomOwnedMediaSchema["placements"] = [],
): RomOwnedMediaSchema {
  return {
    id: 7,
    display_label: "Artwork",
    origin: "provider",
    placements,
    role: "artwork",
    state: "active",
  } as RomOwnedMediaSchema;
}

function currentRom(item = artwork()): DetailedRom {
  return {
    id: 43,
    owned_media: [item],
    updated_at: "2026-12-05T12:00:00Z",
  } as DetailedRom;
}

function setup(item = artwork()) {
  const current = ref(currentRom(item));
  const refreshCanonical = vi.fn().mockResolvedValue(undefined);
  let actions!: ReturnType<typeof useArtworkMedia>;
  const wrapper = mount(
    defineComponent({
      setup() {
        actions = useArtworkMedia({
          rom: () => current.value,
          refreshCanonical,
        });
        return () => null;
      },
    }),
  );
  return { actions, current, refreshCanonical, wrapper };
}

beforeEach(() => {
  vi.clearAllMocks();
  mocks.confirm.mockResolvedValue(true);
  mocks.deleteOwnedMedia.mockResolvedValue(undefined);
  mocks.removeOwnedMediaPlacement.mockResolvedValue(undefined);
  mocks.setOwnedMediaPlacement.mockResolvedValue(undefined);
  mocks.translate.mockImplementation((key: string) => key);
  mocks.uploadOwnedMedia.mockResolvedValue(undefined);
});

describe("useArtworkMedia", () => {
  it("uses the owned-media placement route and refreshes canonical state", async () => {
    const { actions, refreshCanonical, wrapper } = setup();

    await actions.togglePlacement(artwork(), "overview");

    expect(mocks.setOwnedMediaPlacement).toHaveBeenCalledWith({
      romId: 43,
      mediaId: 7,
      surface: "overview",
      expectedVersion: "2026-12-05T12:00:00Z",
    });
    expect(refreshCanonical).toHaveBeenCalledOnce();
    wrapper.unmount();
  });

  it("restores canonical state before reporting a version conflict", async () => {
    mocks.refreshOwnedMedia.mockRejectedValue({
      axios: true,
      response: {
        status: 409,
        data: { detail: { code: "media_catalog_conflict" } },
      },
    });
    const { actions, refreshCanonical, wrapper } = setup();

    await actions.refreshProviderArtwork();

    expect(refreshCanonical).toHaveBeenCalledOnce();
    expect(mocks.warning).toHaveBeenCalledWith(
      "rom.owned-media-order-conflict",
    );
    expect(mocks.error).not.toHaveBeenCalled();
    wrapper.unmount();
  });

  it("keeps failed artwork uploads visible while reconciling successful files", async () => {
    mocks.uploadOwnedMedia
      .mockResolvedValueOnce({ data: { updated_at: "2026-12-05T12:00:01Z" } })
      .mockRejectedValueOnce(new Error("second upload failed"));
    const { actions, refreshCanonical, wrapper } = setup();

    await actions.uploadArtwork([
      new File(["first"], "first.png", { type: "image/png" }),
      new File(["second"], "second.png", { type: "image/png" }),
    ]);

    expect(mocks.uploadOwnedMedia).toHaveBeenCalledTimes(2);
    expect(refreshCanonical).toHaveBeenCalledOnce();
    expect(mocks.translate).toHaveBeenCalledWith("common.uploaded-n", 1);
    expect(mocks.success).toHaveBeenCalledWith("common.uploaded-n");
    expect(mocks.error).toHaveBeenCalledWith("second upload failed");
    expect(actions.uploading.value).toBe(false);
    wrapper.unmount();
  });

  it("deletes provider artwork through the shared owned-media lifecycle", async () => {
    const item = artwork();
    const { actions, refreshCanonical, wrapper } = setup(item);

    await actions.deleteArtwork(item);

    expect(mocks.confirm).toHaveBeenCalledWith({
      title: "rom.delete-artwork-title",
      body: "Artwork",
      confirmText: "common.delete",
      tone: "danger",
    });
    expect(mocks.deleteOwnedMedia).toHaveBeenCalledWith({
      romId: 43,
      mediaId: 7,
      expectedVersion: "2026-12-05T12:00:00Z",
    });
    expect(refreshCanonical).toHaveBeenCalledOnce();
    expect(mocks.success).toHaveBeenCalledWith("rom.owned-media-deleted");
    wrapper.unmount();
  });

  it("does not issue a deletion when its confirmation is declined", async () => {
    mocks.confirm.mockResolvedValue(false);
    const { actions, refreshCanonical, wrapper } = setup();

    await actions.deleteArtwork(artwork());

    expect(mocks.deleteOwnedMedia).not.toHaveBeenCalled();
    expect(refreshCanonical).not.toHaveBeenCalled();
    wrapper.unmount();
  });
});
