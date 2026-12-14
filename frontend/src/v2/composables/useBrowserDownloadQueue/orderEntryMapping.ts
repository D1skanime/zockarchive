import type {
  DownloadOrderEntryResponse,
  DownloadOrderResponse,
  DownloadManifestPlanEntrySchema,
} from "@/__generated__";

/** Resolve the persisted order entry that owns a manifest plan entry. */
export function orderEntryForPlan(
  order: DownloadOrderResponse,
  planEntry: DownloadManifestPlanEntrySchema,
): DownloadOrderEntryResponse {
  const orderEntry = order.entries.find(
    (entry) => String(entry.plan_entry_id) === planEntry.entry_id,
  );
  if (!orderEntry) throw new Error("download_order_entry_missing_from_order");
  return orderEntry;
}
