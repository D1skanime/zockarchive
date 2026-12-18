import { defineStore } from "pinia";
import type { DownloadOrderResponse } from "@/__generated__";
import {
  clearDownloadOrderHistory,
  claimDownloadOrderEntry,
  createDownloadOrder,
  dismissDownloadOrderEntry,
  finishDownloadOrderAttempt,
  getDownloadOrder,
  getDownloadOrders,
  observeDownloadOrderAttempt,
} from "@/v2/services/downloadOrders";

interface DownloadOrdersState {
  orders: Record<string, DownloadOrderResponse>;
  hydratedUserId: number | null;
  syncing: boolean;
  syncError: boolean;
}

export const useDownloadOrdersStore = defineStore("downloadOrders", {
  state: (): DownloadOrdersState => ({
    orders: {},
    hydratedUserId: null,
    syncing: false,
    syncError: false,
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
        this.syncError = false;
      } catch (error) {
        this.syncError = true;
        throw error;
      } finally {
        this.syncing = false;
      }
    },
    clear(): void {
      this.orders = {};
      this.hydratedUserId = null;
      this.syncing = false;
      this.syncError = false;
    },
    async clearHistory(romId?: number): Promise<void> {
      await clearDownloadOrderHistory(romId);
      const orders = await getDownloadOrders();
      this.orders = Object.fromEntries(
        orders.map((order) => [order.id, order]),
      );
      this.syncError = false;
    },
    async dismissGameHistory(romId: number): Promise<void> {
      // The server owns dismissal so clearing a game never touches source files
      // or native downloads already handed to the browser.
      await this.clearHistory(romId);
    },
    async dismissEntry(orderId: string, entryId: string): Promise<void> {
      await dismissDownloadOrderEntry(orderId, entryId);
      const orders = await getDownloadOrders();
      this.orders = Object.fromEntries(
        orders.map((order) => [order.id, order]),
      );
      this.syncError = false;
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
    async create(manifestId: string, mode: "standard" | "enhanced") {
      const order = await createDownloadOrder({
        manifest_id: manifestId,
        mode,
      });
      this.orders[order.id] = order;
      return order;
    },
    async claimAttempt(orderId: string, entryId: string) {
      const attempt = await claimDownloadOrderEntry(orderId, entryId);
      await this.refresh(orderId);
      return attempt;
    },
    async observe(
      orderId: string,
      entryId: string,
      attemptId: string,
      observedBytes: number,
    ) {
      return observeDownloadOrderAttempt(orderId, entryId, attemptId, {
        observed_bytes: observedBytes,
      });
    },
    async finish(
      orderId: string,
      entryId: string,
      attemptId: string,
      outcome: "completed" | "cancelled" | "failed",
      options: {
        durable?: boolean;
        verified?: boolean;
        errorCode?: string;
      } = {},
    ) {
      const order = await finishDownloadOrderAttempt(
        orderId,
        entryId,
        attemptId,
        {
          outcome,
          durable: options.durable ?? false,
          verified: options.verified ?? false,
          error_code: options.errorCode,
        },
      );
      this.orders[order.id] = order;
      return order;
    },
  },
});
