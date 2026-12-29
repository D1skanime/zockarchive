import { flushPromises } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createApp, defineComponent, h, nextTick } from "vue";
import { useIntelligenceReview } from "./index";

const fake = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  confirm: vi.fn(),
  error: vi.fn(),
  replace: vi.fn(),
}));
vi.mock("@/services/api", () => ({
  default: { get: fake.get, post: fake.post },
}));
vi.mock("vue-i18n", () => ({ useI18n: () => ({ t: (key: string) => key }) }));
vi.mock("vue-router", () => ({
  useRoute: () => ({ query: {} }),
  useRouter: () => ({ replace: fake.replace }),
}));
vi.mock("@/v2/composables/useConfirm", () => ({
  useConfirm: () => fake.confirm,
}));
vi.mock("@/v2/composables/useSnackbar", () => ({
  useSnackbar: () => ({ error: fake.error }),
}));

const row = (id: number, status = "open") => ({ id, rom_id: id, status });
const detail = (id: number, status = "open") => ({
  case: row(id, status),
  history_offset: 0,
  links:
    status === "confirmed"
      ? [
          {
            id: 90,
            source_name: "Darkwing Duck (Germany)-d1sk",
            provider: "launchbox",
            provider_id: "18815",
            selected_title: "Disney's Darkwing Duck",
          },
        ]
      : [],
});
const page = (items: ReturnType<typeof row>[]) => ({
  items,
  total: items.length,
  groups: [],
  authority_current: true,
});
const selection = (state = "ready") => ({
  id: "sel-1",
  state,
  selected_count: 1,
  preview: [],
});
let items: ReturnType<typeof row>[];
let owner: ReturnType<typeof useIntelligenceReview>;
let app: ReturnType<typeof createApp>;
async function start() {
  app = createApp(
    defineComponent({
      setup() {
        owner = useIntelligenceReview();
        return () => h("div");
      },
    }),
  );
  app.mount(document.createElement("div"));
  await flushPromises();
  return owner;
}
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}
describe("intelligence review actions", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    items = [row(7), row(8), row(9)];
    fake.get.mockImplementation(async (url: string) => ({
      data: url.endsWith("/cases")
        ? page(items)
        : detail(Number(url.split("/").pop())),
    }));
    fake.post.mockImplementation(async (url: string) => ({
      data: url.endsWith("/membership") ? [] : selection(),
    }));
    fake.confirm.mockResolvedValue(true);
  });
  afterEach(() => {
    app?.unmount();
    vi.useRealTimers();
  });
  it("retains a visible selection, selects another open case and clears empty results", async () => {
    const state = await start();
    await state.openCase(8);
    items = [row(8), row(9)];
    await state.loadPage();
    expect(state.detail.value?.case.id).toBe(8);
    items = [row(9)];
    await state.loadPage();
    await flushPromises();
    expect(state.detail.value?.case.id).toBe(9);
    items = [];
    await state.loadPage();
    expect(state.detail.value).toBeNull();
  });
  it("discards older details after the filtered page replaces the selected case", async () => {
    const state = await start();
    await state.openCase(8);
    const old = deferred<{ data: ReturnType<typeof detail> }>();
    fake.get.mockImplementation(async (url: string) =>
      url.endsWith("/cases")
        ? { data: page(items) }
        : url.endsWith("/8")
          ? old.promise
          : { data: detail(9) },
    );
    const pending = state.openCase(8);
    items = [row(9)];
    await state.loadPage();
    await flushPromises();
    old.resolve({ data: detail(8) });
    await pending;
    expect(state.detail.value?.case.id).toBe(9);
  });
  it("preserves saved confirmation feedback when the confirmed case leaves the page", async () => {
    const state = await start();
    await state.openCase(8);
    items = [row(9)];
    fake.get.mockImplementation(async (url: string) => ({
      data: url.endsWith("/cases")
        ? page(items)
        : detail(
            Number(url.split("/").pop()),
            url.endsWith("/8") ? "confirmed" : "open",
          ),
    }));
    await state.matched(8);
    await flushPromises();
    expect(state.feedback.value?.links[0]).toMatchObject({
      source_name: "Darkwing Duck (Germany)-d1sk",
      provider: "launchbox",
      provider_id: "18815",
    });
    expect(state.detail.value?.case.id).toBe(9);
  });
  it("submits filtered selection, previews and confirms only with approval", async () => {
    const state = await start();
    state.filters.search = "Asterix";
    await nextTick();
    await state.createSelection("filtered");
    expect(fake.post).toHaveBeenCalledWith(
      "/intelligence/review/selections",
      expect.objectContaining({
        mode: "filtered",
        filters: expect.objectContaining({ search: "Asterix" }),
      }),
    );
    await state.selectionAction("preview");
    expect(fake.post).toHaveBeenCalledWith(
      "/intelligence/review/selections/sel-1/preview",
    );
    fake.confirm.mockResolvedValueOnce(false);
    await state.selectionAction("confirm");
    expect(fake.post).not.toHaveBeenCalledWith(
      "/intelligence/review/selections/sel-1/confirm",
    );
    fake.get.mockResolvedValueOnce({ data: selection("complete") });
    await state.selectionAction("confirm");
    expect(fake.post).toHaveBeenCalledWith(
      "/intelligence/review/selections/sel-1/confirm",
    );
  });
  it("reports page and selection failures without success", async () => {
    const state = await start();
    fake.get.mockRejectedValueOnce(new Error("offline"));
    await state.loadPage();
    expect(state.error.value).toBe(true);
    fake.post.mockRejectedValueOnce(new Error("conflict"));
    await state.createSelection("filtered");
    expect(state.selection.value).toBeNull();
    expect(fake.error).toHaveBeenCalledWith("intelligence.selection-changed");
  });
  it("applies status filter and clears a server selection when filters change", async () => {
    const state = await start();
    await state.openCase(8);
    await state.createSelection("filtered");
    expect(state.selection.value?.id).toBe("sel-1");
    vi.useFakeTimers();
    items = [row(7), row(9)];
    state.filters.status = "open";
    await nextTick();
    await vi.advanceTimersByTimeAsync(300);
    expect(state.selection.value).toBeNull();
    expect(state.detail.value?.case.id).toBe(7);
    expect(fake.get).toHaveBeenCalledWith(
      "/intelligence/review/cases",
      expect.objectContaining({
        params: expect.objectContaining({
          status: "open",
          limit: 50,
          offset: 0,
        }),
      }),
    );
  });
  it("sends only the chosen case for explicit inclusion and supports undo", async () => {
    const state = await start();
    await state.createSelection("explicit");
    await state.toggleCase(9, true);
    expect(fake.post).toHaveBeenCalledWith(
      "/intelligence/review/selections/sel-1/inclusions",
      { case_ids: [9] },
    );
    fake.get.mockResolvedValueOnce({ data: selection("undone") });
    await state.selectionAction("undo");
    expect(fake.confirm).toHaveBeenCalledWith(
      expect.objectContaining({ title: "intelligence.undo" }),
    );
    expect(fake.post).toHaveBeenCalledWith(
      "/intelligence/review/selections/sel-1/undo",
    );
  });
});
