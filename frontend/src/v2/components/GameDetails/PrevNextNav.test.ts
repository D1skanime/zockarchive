import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import PrevNextNav from "./PrevNextNav.vue";

const mocks = vi.hoisted(() => ({
  enteredFromGallery: { value: false },
  getRomAt: vi.fn(),
  getRoms: vi.fn(),
  push: vi.fn(),
  romIdIndex: [] as number[],
}));

vi.mock("vue-i18n", () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));
vi.mock("vue-router", async (importOriginal) => ({
  ...(await importOriginal<typeof import("vue-router")>()),
  useRoute: () => ({ query: { tab: "overview" } }),
  useRouter: () => ({ push: mocks.push }),
}));
vi.mock("@/services/api/rom", () => ({ default: { getRoms: mocks.getRoms } }));
vi.mock("@/v2/composables/useGalleryProvenance", () => ({
  useGalleryProvenance: () => ({
    enteredFromGallery: mocks.enteredFromGallery,
  }),
}));
vi.mock("@/v2/stores/galleryRoms", () => ({
  default: () => ({
    getRomAt: mocks.getRomAt,
    romIdIndex: mocks.romIdIndex,
  }),
}));

function invokeButtonAction(
  wrapper: ReturnType<typeof mount<typeof PrevNextNav>>,
  index: number,
) {
  const listener = wrapper.findAllComponents({ name: "ZABtn" })[index]?.vm.$
    .vnode.props?.onClick as (() => void) | undefined;
  expect(listener).toBeTypeOf("function");
  listener?.();
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

describe("PrevNextNav", () => {
  beforeEach(() => {
    mocks.enteredFromGallery.value = false;
    mocks.getRomAt.mockReset();
    mocks.getRoms.mockReset();
    mocks.push.mockReset();
    mocks.romIdIndex = [];
  });

  it("loads alphabetical platform neighbours for a directly opened game", async () => {
    mocks.getRoms.mockResolvedValueOnce({
      data: { rom_id_index: [31, 32, 33] },
    });

    const wrapper = mount(PrevNextNav, {
      props: { romId: 32, platformId: 9 },
      global: { stubs: { ZABtn: false } },
    });
    await flushPromises();

    expect(mocks.getRoms).toHaveBeenCalledWith({
      groupByMetaId: true,
      limit: 1,
      orderBy: "name",
      orderDir: "asc",
      platformIds: [9],
      withCharIndex: false,
      withFilterValues: false,
      withTotal: false,
    });
    expect(wrapper.findAll("button")).toHaveLength(2);

    invokeButtonAction(wrapper, 1);
    expect(mocks.push).toHaveBeenCalledWith({
      name: "rom",
      params: { rom: 33 },
      query: { tab: "overview" },
    });
  });

  it("keeps gallery neighbours local and preserves their next route query", () => {
    mocks.enteredFromGallery.value = true;
    mocks.romIdIndex = [7, 8, 9];

    const wrapper = mount(PrevNextNav, {
      props: { romId: 8, platformId: 9 },
      global: { stubs: { ZABtn: false } },
    });

    expect(mocks.getRoms).not.toHaveBeenCalled();
    invokeButtonAction(wrapper, 0);
    expect(mocks.push).toHaveBeenCalledWith({
      name: "rom",
      params: { rom: 7 },
      query: { tab: "overview" },
    });
  });

  it("ignores a stale platform response after the platform changes", async () => {
    const first = deferred<{ data: { rom_id_index: number[] } }>();
    const second = deferred<{ data: { rom_id_index: number[] } }>();
    mocks.getRoms
      .mockImplementationOnce(() => first.promise)
      .mockImplementationOnce(() => second.promise);

    const wrapper = mount(PrevNextNav, {
      props: { romId: 42, platformId: 9 },
      global: { stubs: { ZABtn: false } },
    });
    await wrapper.setProps({ platformId: 10 });

    first.resolve({ data: { rom_id_index: [41, 42, 43] } });
    await flushPromises();
    expect(wrapper.findAll("button")).toHaveLength(0);

    second.resolve({ data: { rom_id_index: [40, 42, 44] } });
    await flushPromises();
    expect(wrapper.findAll("button")).toHaveLength(2);
  });

  it("hides navigation after the direct-platform request fails", async () => {
    const error = new Error("neighbour request failed");
    const consoleError = vi
      .spyOn(console, "error")
      .mockImplementation(() => {});
    mocks.getRoms.mockRejectedValueOnce(error);

    const wrapper = mount(PrevNextNav, {
      props: { romId: 42, platformId: 9 },
      global: { stubs: { ZABtn: false } },
    });
    await flushPromises();

    expect(wrapper.findAll("button")).toHaveLength(0);
    expect(consoleError).toHaveBeenCalledWith(
      "[PrevNextNav] unable to load platform neighbours",
      error,
    );
    consoleError.mockRestore();
  });
});
