import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { defineComponent, ref, type Ref } from "vue";
import type { RomOwnedMediaSchema } from "@/__generated__";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { useHeroMedia } from "./useHeroMedia";
import type { OwnedMediaMutationContext } from "./useOwnedMediaMutation";

const mocks = vi.hoisted(() => ({
  setActiveOwnedHero: vi.fn(),
  setOwnedHeroFocus: vi.fn(),
  translate: vi.fn((key: string) => key),
}));

vi.mock("vue-i18n", () => ({ useI18n: () => ({ t: mocks.translate }) }));
vi.mock("@/v2/data/adapters/legacy/services/api/rom", () => ({
  default: mocks,
}));

function hero(id: number): RomOwnedMediaSchema {
  return {
    id,
    display_label: `Hero ${id}`,
    origin: "provider",
    placements: [],
    role: "hero",
    state: "active",
    mime_type: "image/webp",
    owned_path: `roms/62/media/${id}.webp`,
    provider: "sgdb",
    provider_media_id: `${id}`,
    created_at: "2026-12-07T12:00:00Z",
    updated_at: "2026-12-07T12:00:00Z",
  };
}

function mountHeroMedia(
  rom: Ref<DetailedRom>,
  mutation: OwnedMediaMutationContext,
) {
  let actions!: ReturnType<typeof useHeroMedia>;
  const wrapper = mount(
    defineComponent({
      setup() {
        actions = useHeroMedia({ rom: () => rom.value, mutation });
        return () => null;
      },
    }),
  );
  return { actions, wrapper };
}

describe("useHeroMedia", () => {
  it("selects and clears a Hero through the versioned role-specific request", async () => {
    const rom = ref({
      id: 62,
      updated_at: "2026-12-07T12:00:00Z",
      active_owned_hero_media_id: 17,
      owned_media: [hero(17), hero(18)],
    } as DetailedRom);
    const runMutation = vi.fn(async (_id, action: () => Promise<unknown>) =>
      action(),
    );
    const mutation = {
      uploading: ref(false),
      uploadProgress: ref({}),
      mutatingId: ref<number | null>(null),
      errorMessage: vi.fn(),
      recoverFromConflict: vi.fn(),
      runMutation,
      uploadMedia: vi.fn(),
      deleteMedia: vi.fn(),
    } as unknown as OwnedMediaMutationContext;
    mocks.setActiveOwnedHero.mockResolvedValue(undefined);
    const { actions, wrapper } = mountHeroMedia(rom, mutation);

    await actions.selectHero(hero(18));
    await actions.clearHero();

    expect(mocks.setActiveOwnedHero).toHaveBeenNthCalledWith(1, {
      romId: 62,
      mediaId: 18,
      expectedVersion: "2026-12-07T12:00:00Z",
    });
    expect(mocks.setActiveOwnedHero).toHaveBeenNthCalledWith(2, {
      romId: 62,
      mediaId: null,
      expectedVersion: "2026-12-07T12:00:00Z",
    });
    expect(actions.heroUrls.value).toEqual([
      "/api/roms/62/media/17/content",
      "/api/roms/62/media/18/content",
    ]);
    wrapper.unmount();
  });

  it("persists and resets a complete focus pair through the shared mutation lifecycle", async () => {
    const rom = ref({
      id: 62,
      updated_at: "2026-12-07T12:00:00Z",
      active_owned_hero_media_id: 17,
      owned_media: [hero(17)],
    } as DetailedRom);
    const runMutation = vi.fn(async (_id, action: () => Promise<unknown>) =>
      action(),
    );
    const mutation = {
      uploading: ref(false),
      uploadProgress: ref({}),
      mutatingId: ref<number | null>(null),
      errorMessage: vi.fn(),
      recoverFromConflict: vi.fn(),
      runMutation,
      uploadMedia: vi.fn(),
      deleteMedia: vi.fn(),
    } as unknown as OwnedMediaMutationContext;
    mocks.setOwnedHeroFocus.mockResolvedValue(undefined);
    const { actions, wrapper } = mountHeroMedia(rom, mutation);

    await actions.saveFocus(17, 10, 35);
    await actions.resetFocus(17);

    expect(runMutation).toHaveBeenNthCalledWith(1, 17, expect.any(Function));
    expect(runMutation).toHaveBeenNthCalledWith(2, 17, expect.any(Function));
    expect(mocks.setOwnedHeroFocus).toHaveBeenNthCalledWith(1, {
      romId: 62,
      mediaId: 17,
      focusX: 10,
      focusY: 35,
      expectedVersion: "2026-12-07T12:00:00Z",
    });
    expect(mocks.setOwnedHeroFocus).toHaveBeenNthCalledWith(2, {
      romId: 62,
      mediaId: 17,
      focusX: null,
      focusY: null,
      expectedVersion: "2026-12-07T12:00:00Z",
    });
    wrapper.unmount();
  });

  it("leaves focus persistence errors with the shared mutation owner", async () => {
    const rom = ref({
      id: 62,
      updated_at: "2026-12-07T12:00:00Z",
      active_owned_hero_media_id: 17,
      owned_media: [hero(17)],
    } as DetailedRom);
    const expectedError = new Error("focus unavailable");
    const runMutation = vi.fn(async (_id, action: () => Promise<unknown>) =>
      action(),
    );
    const mutation = {
      uploading: ref(false),
      uploadProgress: ref({}),
      mutatingId: ref<number | null>(null),
      errorMessage: vi.fn(),
      recoverFromConflict: vi.fn(),
      runMutation,
      uploadMedia: vi.fn(),
      deleteMedia: vi.fn(),
    } as unknown as OwnedMediaMutationContext;
    mocks.setOwnedHeroFocus.mockRejectedValue(expectedError);
    const { actions, wrapper } = mountHeroMedia(rom, mutation);

    await expect(actions.saveFocus(17, 10, 35)).rejects.toThrow(expectedError);
    expect(runMutation).toHaveBeenCalledWith(17, expect.any(Function));
    wrapper.unmount();
  });
});
