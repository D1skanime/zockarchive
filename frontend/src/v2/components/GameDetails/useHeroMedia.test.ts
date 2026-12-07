import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { defineComponent, ref } from "vue";
import type { RomOwnedMediaSchema } from "@/__generated__";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { useHeroMedia } from "./useHeroMedia";
import type { OwnedMediaMutationContext } from "./useOwnedMediaMutation";

const mocks = vi.hoisted(() => ({
  setActiveOwnedHero: vi.fn(),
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
    let actions!: ReturnType<typeof useHeroMedia>;
    const wrapper = mount(
      defineComponent({
        setup() {
          actions = useHeroMedia({ rom: () => rom.value, mutation });
          return () => null;
        },
      }),
    );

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
});
