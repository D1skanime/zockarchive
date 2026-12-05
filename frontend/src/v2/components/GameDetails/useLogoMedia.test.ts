import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent, ref } from "vue";
import type { RomOwnedMediaSchema } from "@/__generated__";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { useLogoMedia } from "./useLogoMedia";

const mocks = vi.hoisted(() => ({
  confirm: vi.fn(),
  error: vi.fn(),
  setActiveOwnedLogo: vi.fn(),
  success: vi.fn(),
  translate: vi.fn((key: string) => key),
  uploadOwnedMedia: vi.fn(),
}));

vi.mock("vue-i18n", () => ({ useI18n: () => ({ t: mocks.translate }) }));
vi.mock("@/v2/composables/useConfirm", () => ({
  useConfirm: () => mocks.confirm,
}));
vi.mock("@/v2/composables/useSnackbar", () => ({ useSnackbar: () => mocks }));
vi.mock("@/v2/data/adapters/legacy/services/api/rom", () => ({
  default: mocks,
}));

function logo(id: number): RomOwnedMediaSchema {
  return {
    id,
    display_label: `Logo ${id}`,
    origin: "upload",
    placements: [],
    role: "logo",
    state: "active",
    mime_type: "image/png",
    owned_path: `roms/43/media/upload/logo-${id}.png`,
    provider: null,
    provider_media_id: null,
    created_at: "2026-12-05T12:00:00Z",
    updated_at: "2026-12-05T12:00:00Z",
  };
}

function currentRom(activeLogoId: number | null = null): DetailedRom {
  return {
    id: 43,
    active_owned_logo_media_id: activeLogoId,
    owned_media: [logo(17), logo(18)],
    updated_at: "2026-12-05T12:00:00Z",
  } as DetailedRom;
}

function setup(activeLogoId: number | null = null) {
  const current = ref(currentRom(activeLogoId));
  const uploading = ref(false);
  const uploadProgress = ref<Record<string, number>>({});
  const mutatingId = ref<number | null>(null);
  const refreshCanonical = vi.fn().mockResolvedValue(undefined);
  const recoverFromConflict = vi.fn().mockResolvedValue(false);
  const errorMessage = vi.fn(() => "request failed");
  let actions!: ReturnType<typeof useLogoMedia>;
  const wrapper = mount(
    defineComponent({
      setup() {
        actions = useLogoMedia({
          rom: () => current.value,
          uploading,
          uploadProgress,
          mutatingId,
          refreshCanonical,
          recoverFromConflict,
          errorMessage,
        });
        return () => null;
      },
    }),
  );
  return {
    actions,
    errorMessage,
    mutatingId,
    recoverFromConflict,
    refreshCanonical,
    uploading,
    uploadProgress,
    wrapper,
  };
}

beforeEach(() => {
  vi.clearAllMocks();
  mocks.translate.mockImplementation((key: string) => key);
  mocks.uploadOwnedMedia.mockResolvedValue({
    data: { updated_at: "2026-12-05T12:00:01Z" },
  });
  mocks.setActiveOwnedLogo.mockResolvedValue(undefined);
});

describe("useLogoMedia", () => {
  it("uploads multiple logo candidates sequentially with the canonical version", async () => {
    const { actions, refreshCanonical, uploading, uploadProgress, wrapper } =
      setup();
    const first = new File(["first"], "first.png", { type: "image/png" });
    const second = new File(["second"], "second.png", { type: "image/png" });

    await actions.uploadLogos([first, second]);

    expect(mocks.uploadOwnedMedia).toHaveBeenNthCalledWith(1, {
      romId: 43,
      role: "logo",
      file: first,
      expectedVersion: "2026-12-05T12:00:00Z",
      onUploadProgress: expect.any(Function),
    });
    expect(mocks.uploadOwnedMedia).toHaveBeenNthCalledWith(2, {
      romId: 43,
      role: "logo",
      file: second,
      expectedVersion: "2026-12-05T12:00:01Z",
      onUploadProgress: expect.any(Function),
    });
    expect(refreshCanonical).toHaveBeenCalledOnce();
    expect(mocks.success).toHaveBeenCalledWith("common.uploaded-n");
    expect(uploading.value).toBe(false);
    expect(uploadProgress.value).toEqual({});
    wrapper.unmount();
  });

  it("selects and clears the active logo through the protected route", async () => {
    const selected = setup();

    await selected.actions.selectLogo(logo(18));

    expect(mocks.setActiveOwnedLogo).toHaveBeenCalledWith({
      romId: 43,
      mediaId: 18,
      expectedVersion: "2026-12-05T12:00:00Z",
    });
    expect(selected.refreshCanonical).toHaveBeenCalledOnce();
    expect(selected.mutatingId.value).toBeNull();
    selected.wrapper.unmount();

    vi.clearAllMocks();
    mocks.setActiveOwnedLogo.mockResolvedValue(undefined);
    const cleared = setup(18);

    await cleared.actions.clearLogo();

    expect(mocks.setActiveOwnedLogo).toHaveBeenCalledWith({
      romId: 43,
      mediaId: null,
      expectedVersion: "2026-12-05T12:00:00Z",
    });
    expect(cleared.refreshCanonical).toHaveBeenCalledOnce();
    expect(cleared.mutatingId.value).toBeNull();
    cleared.wrapper.unmount();
  });

  it("restores authoritative state on an active-logo version conflict", async () => {
    mocks.setActiveOwnedLogo.mockRejectedValue({ response: { status: 409 } });
    const {
      actions,
      errorMessage,
      recoverFromConflict,
      refreshCanonical,
      wrapper,
    } = setup();
    recoverFromConflict.mockResolvedValue(true);

    await actions.selectLogo(logo(18));

    expect(recoverFromConflict).toHaveBeenCalledOnce();
    expect(refreshCanonical).not.toHaveBeenCalled();
    expect(errorMessage).not.toHaveBeenCalled();
    expect(mocks.error).not.toHaveBeenCalled();
    wrapper.unmount();
  });

  it("reports an unrecoverable active-logo mutation failure", async () => {
    const failure = new Error("request failed");
    mocks.setActiveOwnedLogo.mockRejectedValue(failure);
    const { actions, errorMessage, recoverFromConflict, wrapper } = setup();
    recoverFromConflict.mockResolvedValue(false);

    await actions.selectLogo(logo(18));

    expect(recoverFromConflict).toHaveBeenCalledWith(failure);
    expect(errorMessage).toHaveBeenCalledWith(failure);
    expect(mocks.error).toHaveBeenCalledWith("request failed");
    wrapper.unmount();
  });
});
