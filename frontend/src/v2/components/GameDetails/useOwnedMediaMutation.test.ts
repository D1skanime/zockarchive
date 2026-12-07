import { mount } from "@vue/test-utils";
import axios from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent } from "vue";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { useOwnedMediaMutation } from "./useOwnedMediaMutation";

const mocks = vi.hoisted(() => ({
  confirm: vi.fn(),
  error: vi.fn(),
  success: vi.fn(),
  translate: vi.fn((key: string) => key),
  uploadOwnedMedia: vi.fn(),
  warning: vi.fn(),
}));

vi.mock("vue-i18n", () => ({ useI18n: () => ({ t: mocks.translate }) }));
vi.mock("@/v2/composables/useConfirm", () => ({
  useConfirm: () => mocks.confirm,
}));
vi.mock("@/v2/composables/useSnackbar", () => ({
  useSnackbar: () => mocks,
}));
vi.mock("@/v2/data/adapters/legacy/services/api/rom", () => ({
  default: mocks,
}));

function setup() {
  const refreshCanonical = vi.fn().mockResolvedValue(undefined);
  const rom = { id: 62, updated_at: "2026-12-07T12:00:00Z" } as DetailedRom;
  let mutation!: ReturnType<typeof useOwnedMediaMutation>;
  const wrapper = mount(
    defineComponent({
      setup() {
        mutation = useOwnedMediaMutation({ rom: () => rom, refreshCanonical });
        return () => null;
      },
    }),
  );
  return { mutation, refreshCanonical, wrapper };
}

function axiosError(status: number, data: unknown) {
  const error = new axios.AxiosError("request failed");
  error.response = { status, data } as typeof error.response;
  return error;
}

describe("useOwnedMediaMutation", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.translate.mockImplementation((key: string) => key);
  });

  it.each([
    [413, { detail: { code: "media_too_large", limit_bytes: 10 } }],
    [413, { code: "media_too_large", limit_bytes: 10 }],
    [413, { detail: "gateway limit" }],
  ])(
    "maps upload limit response %s to the localized size key",
    (status, data) => {
      const { mutation, wrapper } = setup();
      expect(mutation.errorMessage(axiosError(status, data))).toBe(
        "rom.owned-media-upload-too-large",
      );
      wrapper.unmount();
    },
  );

  it("keeps validation distinct and clears upload progress after failure", async () => {
    mocks.uploadOwnedMedia.mockRejectedValueOnce(
      axiosError(422, { detail: { code: "invalid_visual_media" } }),
    );
    const { mutation, wrapper } = setup();
    const file = new File(["invalid"], "hero.webp", { type: "image/webp" });

    await mutation.uploadMedia("hero", [file]);

    expect(mocks.uploadOwnedMedia).toHaveBeenCalledWith({
      romId: 62,
      role: "hero",
      file,
      expectedVersion: "2026-12-07T12:00:00Z",
      onUploadProgress: expect.any(Function),
    });
    expect(mocks.error).toHaveBeenCalledWith("rom.owned-media-upload-failed");
    expect(mutation.uploading.value).toBe(false);
    expect(mutation.uploadProgress.value).toEqual({});
    wrapper.unmount();
  });
});
