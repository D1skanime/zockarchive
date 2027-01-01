import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import useActivityStore from "@/stores/activity";

const { getAllActivity, on, connect, handlers } = vi.hoisted(() => ({
  getAllActivity: vi.fn(),
  on: vi.fn(),
  connect: vi.fn(),
  handlers: {} as Record<string, () => void>,
}));
vi.mock("@/services/api/activity", () => ({ default: { getAllActivity } }));
vi.mock("@/services/socket", () => ({
  default: { connected: false, on, connect },
}));

const entry = (romId: number, device = "device") => ({
  user_id: 1,
  username: "user",
  avatar_path: "",
  rom_id: romId,
  rom_name: `game ${romId}`,
  rom_cover_path: "",
  screenshot_path: "",
  platform_slug: "",
  platform_name: "",
  device_id: device,
  device_type: "web",
  started_at: "2026-01-01T00:00:00Z",
});

describe("activity projection", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    on.mockImplementation((event, handler) => {
      handlers[event] = handler;
    });
  });

  it("refreshes authorized activity when an identity-free invalidation arrives", async () => {
    const store = useActivityStore();
    store.activities = [entry(12)];
    getAllActivity.mockResolvedValue({ data: [entry(11)] });
    store.initSocket();
    store.initSocket();
    expect(connect).toHaveBeenCalledTimes(1);
    expect(on).toHaveBeenCalledTimes(3);
    handlers["activity:invalidate"]();
    await vi.waitFor(() => expect(store.activities).toEqual([entry(11)]));
    expect(store.initialized).toBe(true);
  });

  it("keeps the previous projection on a failed refresh", async () => {
    const store = useActivityStore();
    store.activities = [entry(11)];
    getAllActivity.mockRejectedValue(new Error("offline"));
    const error = vi.spyOn(console, "error").mockImplementation(() => {});
    await store.fetchAll();
    expect(store.activities).toEqual([entry(11)]);
    expect(store.initialized).toBe(false);
    error.mockRestore();
  });

  it("updates and clears only the matching user and device", () => {
    const store = useActivityStore();
    store.handleUpdate(entry(11));
    store.handleUpdate(entry(12, "other"));
    store.handleUpdate(entry(13));
    expect(store.getByRomId(13)).toEqual([entry(13)]);
    store.handleClear({ user_id: 1, device_id: "device", rom_id: 13 });
    expect(store.activities).toEqual([entry(12, "other")]);
  });
});
