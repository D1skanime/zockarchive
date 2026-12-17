import { flushPromises, mount } from "@vue/test-utils";
import { createPinia } from "pinia";
import { afterEach, describe, expect, it, vi } from "vitest";
import { inject, nextTick } from "vue";
import {
  BACKGROUND_ART_KEY,
  type SetBackgroundArt,
} from "@/v2/composables/useBackgroundArt";
import AppLayout from "./AppLayout.vue";

const mocks = vi.hoisted(() => ({
  collections: {
    allCollections: [],
    fetchCollections: vi.fn(),
    smartCollections: [],
    fetchSmartCollections: vi.fn(),
  },
  platforms: {
    allPlatforms: [],
    fetchPlatforms: vi.fn().mockResolvedValue(undefined),
  },
  streaming: { fetchConfig: vi.fn() },
}));

vi.mock("vue-router", async (importOriginal) => ({
  ...(await importOriginal<typeof import("vue-router")>()),
  useRouter: () => ({}),
}));
vi.mock("@/v2/components/AppShell/AppNav.vue", () => ({
  default: { template: "<div />" },
}));
vi.mock("@/v2/components/AppShell/BottomNav.vue", () => ({
  default: { template: "<div />" },
}));
vi.mock("@/v2/components/AppShell/CrtOverlay.vue", () => ({
  default: { template: "<div />" },
}));
vi.mock("@/v2/components/Dialogs/GlobalDialogs.vue", () => ({
  default: { template: "<div />" },
}));
vi.mock("@/v2/components/Soundtrack/MiniPlayer.vue", () => ({
  default: { template: "<div />" },
}));
vi.mock("@/v2/composables/useBreakpoint", () => ({
  installBreakpointAttribute: vi.fn(),
}));
vi.mock("@/v2/composables/useCan", () => ({
  installPermissionsHydration: vi.fn(),
}));
vi.mock("@/v2/composables/useDebugMode", () => ({
  useDebugMode: () => ({ enabled: { value: false } }),
}));
vi.mock("@/v2/composables/useGalleryProvenance", () => ({
  installGalleryProvenance: () => () => undefined,
}));
vi.mock("@/v2/composables/useGamepad", () => ({
  useGamepad: () => ({ install: vi.fn() }),
}));
vi.mock("@/v2/composables/useGlobalHotkeys", () => ({
  useGlobalHotkeys: () => ({ install: vi.fn() }),
}));
vi.mock("@/v2/composables/useInputModality", () => ({
  useInputModality: () => ({ install: vi.fn() }),
}));
vi.mock("@/v2/composables/usePlatformIconCache", () => ({
  prefetchPlatformIcons: vi.fn(),
}));
vi.mock("@/v2/composables/useReducedMotionRootClass", () => ({
  useReducedMotionRootClass: vi.fn(),
}));
vi.mock("@/v2/composables/useScanLifecycle", () => ({
  installScanLifecycle: vi.fn(),
}));
vi.mock("@/v2/composables/useViewTransition", () => ({
  installBackMorph: () => () => undefined,
}));
vi.mock("@/v2/data/adapters/legacy/stores/collections", () => ({
  default: () => mocks.collections,
}));
vi.mock("@/v2/data/adapters/legacy/stores/platforms", () => ({
  default: () => mocks.platforms,
}));
vi.mock("@/v2/data/adapters/legacy/stores/streaming", () => ({
  useStreamingStore: () => mocks.streaming,
}));

type ImageRecord = EventTarget & {
  decode: ReturnType<typeof vi.fn>;
  naturalWidth: number;
  src: string;
};

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((resolvePromise) => {
    resolve = resolvePromise;
  });
  return { promise, resolve };
}

const BackgroundArtStub = {
  props: {
    activeLayer: { type: String, required: true },
    layerA: { type: String, default: null },
    layerB: { type: String, default: null },
  },
  template: `<div data-background :data-active="activeLayer" :data-a="layerA" :data-b="layerB" />`,
};

const BackgroundConsumer = {
  setup() {
    const setBackground = inject<SetBackgroundArt>(BACKGROUND_ART_KEY);
    if (!setBackground) throw new Error("missing background provider");
    return { setBackground };
  },
  template: "<div />",
};

function mountLayout() {
  return mount(AppLayout, {
    global: {
      plugins: [createPinia()],
      stubs: {
        BackgroundArt: BackgroundArtStub,
        RouterView: BackgroundConsumer,
      },
    },
  });
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  mocks.collections.fetchCollections.mockReset();
  mocks.collections.fetchSmartCollections.mockReset();
  mocks.platforms.fetchPlatforms.mockReset();
  mocks.streaming.fetchConfig.mockReset();
});

describe("AppLayout background cross-fade", () => {
  it("keeps the active layer until the next image is decoded, then switches the inactive layer", async () => {
    vi.useFakeTimers();
    const images: Array<
      ImageRecord & { ready: ReturnType<typeof deferred<void>> }
    > = [];
    vi.stubGlobal(
      "Image",
      class extends EventTarget {
        decoding = "";
        naturalWidth = 100;
        src = "";
        ready = deferred<void>();
        decode = vi.fn(() => this.ready.promise);

        constructor() {
          super();
          images.push(
            this as ImageRecord & { ready: ReturnType<typeof deferred<void>> },
          );
        }
      },
    );
    const frames: FrameRequestCallback[] = [];
    vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
      frames.push(callback);
      return frames.length;
    });

    const wrapper = mountLayout();
    const consumer = wrapper.getComponent(BackgroundConsumer);
    const setBackground = consumer.vm.setBackground as SetBackgroundArt;

    setBackground("/first.png");
    vi.advanceTimersByTime(80);
    expect(wrapper.get("[data-background]").attributes("data-active")).toBe(
      "a",
    );
    expect(
      wrapper.get("[data-background]").attributes("data-b"),
    ).toBeUndefined();

    images[0].dispatchEvent(new Event("load"));
    images[0].ready.resolve();
    await flushPromises();
    await nextTick();
    frames.splice(0).forEach((frame) => frame(0));
    await nextTick();
    expect(wrapper.get("[data-background]").attributes("data-active")).toBe(
      "b",
    );
    expect(wrapper.get("[data-background]").attributes("data-b")).toBe(
      "/first.png",
    );

    setBackground("/second.png");
    vi.advanceTimersByTime(80);
    expect(wrapper.get("[data-background]").attributes("data-active")).toBe(
      "b",
    );
    expect(
      wrapper.get("[data-background]").attributes("data-a"),
    ).toBeUndefined();

    images[1].dispatchEvent(new Event("load"));
    images[1].ready.resolve();
    await flushPromises();
    await nextTick();
    frames.splice(0).forEach((frame) => frame(0));
    await nextTick();
    expect(wrapper.get("[data-background]").attributes("data-active")).toBe(
      "a",
    );
    expect(wrapper.get("[data-background]").attributes("data-a")).toBe(
      "/second.png",
    );
    wrapper.unmount();
  });
});
