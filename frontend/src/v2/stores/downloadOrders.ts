import { defineStore } from "pinia";
import type { DownloadOrderResponse } from "@/__generated__";
import {
  claimDownloadOrderEntry,
  getDownloadOrder,
  getDownloadOrders,
} from "@/v2/services/downloadOrders";

interface DownloadOrdersState {
  orders: Record<string, DownloadOrderResponse>;
  hydratedUserId: number | null;
  syncing: boolean;
}

export const useDownloadOrdersStore = defineStore("downloadOrders", {
  state: (): DownloadOrdersState => ({
    orders: {},
    hydratedUserId: null,
    syncing: false,
  }),
  actions: {
    async hydrate(userId: number): Promise<void> {
      if (this.hydratedUserId === userId) return;
      await this.resync(userId);
    },
    async resync(userId: number): Promise<void> {
      if (this.syncing) return;
      this.syncing = true;
      try {
        const orders = await getDownloadOrders();
        this.orders = Object.fromEntries(
          orders.map((order) => [order.id, order]),
        );
        this.hydratedUserId = userId;
      } finally {
        this.syncing = false;
      }
    },
    clear(): void {
      this.orders = {};
      this.hydratedUserId = null;
      this.syncing = false;
    },
    async refresh(orderId: string): Promise<DownloadOrderResponse> {
      const order = await getDownloadOrder(orderId);
      this.orders[order.id] = order;
      return order;
    },
    async claim(orderId: string, entryId: string): Promise<void> {
      await claimDownloadOrderEntry(orderId, entryId);
      await this.refresh(orderId);
    },
  },
});
