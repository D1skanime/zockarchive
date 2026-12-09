import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import GameHeroBanner from "./GameHeroBanner.vue";

vi.mock("@/v2/composables/useReducedMotion", () => ({
  useReducedMotion: () => ({ enabled: { value: false } }),
}));

function heroRom(
  mimeType: "image/webp" | "video/webm",
  focusX: number | null,
  focusY: number | null,
) {
  return {
    id: 25,
    active_owned_hero_media_id: 1798,
    active_owned_hero_content_url: "/api/roms/25/media/1798/content",
    owned_media: [
      {
        id: 1798,
        display_label: "Hero",
        role: "hero",
        state: "active",
        owned_path: "roms/25/media/1798.webp",
        mime_type: mimeType,
        focus_x: focusX,
        focus_y: focusY,
      },
    ],
  } as DetailedRom;
}

describe("GameHeroBanner", () => {
  it("emits intrinsic image dimensions and applies the persisted focus", async () => {
    const wrapper = mount(GameHeroBanner, {
      props: { rom: heroRom("image/webp", 10, 35) },
    });
    const image = wrapper.get(".r-v2-hero__media").element as HTMLImageElement;
    Object.defineProperties(image, {
      naturalWidth: { configurable: true, value: 1920 },
      naturalHeight: { configurable: true, value: 620 },
    });

    await wrapper.get(".r-v2-hero__media").trigger("load");

    expect(image.style.objectPosition).toBe("10% 35%");
    expect(wrapper.emitted("hero-stage-change")).toEqual([
      [{ width: 1920, height: 620 }],
    ]);
  });

  it("uses the documented focus fallback and emits WebM metadata dimensions", async () => {
    const wrapper = mount(GameHeroBanner, {
      props: { rom: heroRom("video/webm", null, null) },
    });
    const video = wrapper.get(".r-v2-hero__media").element as HTMLVideoElement;
    Object.defineProperties(video, {
      videoWidth: { configurable: true, value: 3840 },
      videoHeight: { configurable: true, value: 1240 },
    });

    await wrapper.get(".r-v2-hero__media").trigger("loadedmetadata");

    expect(video.style.objectPosition).toBe("50% 30%");
    expect(wrapper.emitted("hero-stage-change")).toEqual([
      [{ width: 3840, height: 1240 }],
    ]);
  });

  it("marks unusable Hero media unavailable through the error handler", async () => {
    const wrapper = mount(GameHeroBanner, {
      props: { rom: heroRom("image/webp", 10, 35) },
    });

    await wrapper.get(".r-v2-hero__media").trigger("error");
    await nextTick();

    expect(wrapper.emitted("hero-stage-change")).toEqual([[null]]);
    expect(wrapper.find(".r-v2-hero").exists()).toBe(false);
  });
});
