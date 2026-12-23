import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { DownloadOrderResponse } from "@/__generated__";
import { useDownloadOrdersStore } from "./downloadOrders";

const { clearDownloadOrderHistory, getDownloadOrders } = vi.hoisted(() => ({
  clearDownloadOrderHistory: vi.fn(),
  getDownloadOrders: vi.fn(),
}));

vi.mock("@/v2/services/downloadOrders", () => ({
  clearDownloadOrderHistory,
  getDownloadOrders,
}));

function order(id: string): DownloadOrderResponse {
  return {
    id,
    manifest_id: `manifest-${id}`,
    rom_id: 25,
    rom_name: "Diablo IV",
    platform_name: "PC",
    mode: "standard",
    status: "active",
    entries: [],
  };
}

describe("download order overview history", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    clearDownloadOrderHistory.mockReset();
    getDownloadOrders.mockReset();
  });

  it("dismisses a ROM's inactive history on the server and uses the reloaded list", async () => {
    const store = useDownloadOrdersStore();
    store.orders = { old: order("old") };
    clearDownloadOrderHistory.mockResolvedValue(undefined);
    getDownloadOrders.mockResolvedValue([order("active")]);

    await store.clearHistory(25);

    expect(clearDownloadOrderHistory).toHaveBeenCalledOnce();
    expect(clearDownloadOrderHistory).toHaveBeenCalledWith(25);
    expect(getDownloadOrders).toHaveBeenCalledOnce();
    expect(store.orders).toEqual({ active: order("active") });
    expect(store.syncError).toBe(false);
  });

  it("clears the global overview through the persistent server history", async () => {
    const store = useDownloadOrdersStore();
    store.orders = { old: order("old") };
    clearDownloadOrderHistory.mockResolvedValue(undefined);
    getDownloadOrders.mockResolvedValue([]);

    await store.clearHistory();

    expect(clearDownloadOrderHistory).toHaveBeenCalledWith(undefined);
    expect(getDownloadOrders).toHaveBeenCalledOnce();
    expect(store.orders).toEqual({});
    expect(store.syncError).toBe(false);
  });

  it("keeps the visible history when dismissing it fails", async () => {
    const store = useDownloadOrdersStore();
    store.orders = { visible: order("visible") };
    const failure = new Error("history_unavailable");
    clearDownloadOrderHistory.mockRejectedValue(failure);

    await expect(store.clearHistory(25)).rejects.toThrow("history_unavailable");

    expect(getDownloadOrders).not.toHaveBeenCalled();
    expect(store.orders).toEqual({ visible: order("visible") });
  });
});
