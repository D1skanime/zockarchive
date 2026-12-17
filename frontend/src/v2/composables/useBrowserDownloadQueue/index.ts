import { computed, ref } from "vue";
import type {
  DownloadOrderEntryResponse,
  DownloadOrderResponse,
  DownloadManifestPlanEntrySchema,
  DownloadManifestResponse,
} from "@/__generated__";
import api from "@/v2/data/adapters/legacy/services/api";
import configApi from "@/v2/data/adapters/legacy/services/api/config";
import { useDownloadOrdersStore } from "@/v2/stores/downloadOrders";
import { getBrowserDownloadQueueConcurrency } from "./config";
import {
  downloadEnhancedPart,
  type PartIntegrity,
  validateCommittedPart,
} from "./enhancedParts";
import { getCommittedPart, getOrderRoot, saveOrderRoot } from "./localJournal";
import { handOffNativeDownload } from "./nativeHandoff";
import { orderEntryForPlan } from "./orderEntryMapping";
import { reconstructOriginal } from "./reconstruct";
import { DownloadScheduler } from "./scheduler";

type DirectoryPicker = (options?: {
  mode?: "readwrite";
}) => Promise<FileSystemDirectoryHandle>;
type EnhancedWindow = Window & { showDirectoryPicker?: DirectoryPicker };

export const ENHANCED_MEMBER_TIMEOUT_MS = 30_000;

/** A non-progressing FSA transfer must release its scheduler slot. */
export function createEnhancedInactivityTimeout(onTimeout: () => void) {
  let timeoutId: ReturnType<typeof setTimeout> | undefined;
  const refresh = () => {
    if (timeoutId !== undefined) clearTimeout(timeoutId);
    timeoutId = setTimeout(onTimeout, ENHANCED_MEMBER_TIMEOUT_MS);
  };
  refresh();
  return {
    refresh,
    clear: () => {
      if (timeoutId !== undefined) clearTimeout(timeoutId);
      timeoutId = undefined;
    },
  };
}

export function getEnhancedDirectoryPicker(): DirectoryPicker | undefined {
  if (typeof window === "undefined") return undefined;
  return (window as EnhancedWindow).showDirectoryPicker;
}

export function isEnhancedDownloadSupported(): boolean {
  return typeof getEnhancedDirectoryPicker() === "function";
}

export function validateEnhancedResponse(
  response: Response,
  offset: number,
  size: number,
): boolean {
  if (offset === 0) return response.status === 200;
  return (
    response.status === 206 &&
    response.headers.get("Content-Range") ===
      `bytes ${offset}-${size - 1}/${size}`
  );
}

export function getAttributedDownloadUrl(
  download: string,
  transferId: string,
  itemId: number,
): string {
  const separator = download.includes("?") ? "&" : "?";
  return `${download}${separator}transfer_id=${encodeURIComponent(transferId)}&item_id=${itemId}`;
}

export type BrowserQueueItem = {
  file_id: string;
  destination: string;
  download: string;
  size: number;
  sha256: string;
  snapshot: string;
  orderEntryId?: string;
  entry?: DownloadManifestPlanEntrySchema;
  observedBytes?: number;
  transferItemId?: number;
  status:
    | "queued"
    | "handed_to_browser"
    | "browser_outcome_unknown"
    | "downloading"
    | "paused"
    | "committed"
    | "verified"
    | "failed"
    | "cancelled"
    | "stale";
};

const items = ref<BrowserQueueItem[]>([]);
const sessionId = ref<string | null>(null);
const starting = ref(false);
const operations = new Map<
  string,
  {
    controller: AbortController;
    reason: "pause" | "cancel" | "timeout" | null;
  }
>();
let enhancedRoot: FileSystemDirectoryHandle | null = null;
let activeManifest: DownloadManifestResponse | null = null;

function planEntries(
  manifest: DownloadManifestResponse,
): DownloadManifestPlanEntrySchema[] {
  return (
    manifest.transfer_plan?.entries.filter(
      (entry) =>
        entry.kind === "archive_member" || entry.kind === "original_companion",
    ) ?? []
  );
}

function itemForEntry(
  manifest: DownloadManifestResponse,
  entry: DownloadManifestPlanEntrySchema,
  orderEntry: DownloadOrderEntryResponse,
): BrowserQueueItem {
  const member = manifest.members.find(
    (candidate) => candidate.file_id === entry.member_id,
  );
  if (!member || !entry.download)
    throw new Error("download_plan_member_missing");
  if (orderEntry.plan_entry_id !== entry.entry_id)
    throw new Error("download_order_entry_plan_mismatch");
  return {
    ...member,
    file_id: entry.entry_id,
    destination: entry.destination,
    download: entry.download,
    size: entry.byte_length,
    sha256: entry.evidence_sha256 ?? member.sha256,
    orderEntryId: orderEntry.id,
    entry,
    observedBytes: 0,
    status: "queued",
  };
}

function integrityForEntry(
  manifest: DownloadManifestResponse,
  entry: DownloadManifestPlanEntrySchema,
): PartIntegrity {
  if (entry.evidence_sha256) {
    return { blocks: [], sha256: entry.evidence_sha256 };
  }
  const start = entry.byte_offset;
  const end = start + entry.byte_length;
  const evidence = (manifest.transfer_plan?.entries ?? [])
    .filter(
      (candidate) =>
        candidate.kind === "digest_block" &&
        candidate.source_version_id === entry.source_version_id &&
        candidate.byte_offset >= start &&
        candidate.byte_offset + candidate.byte_length <= end &&
        !!candidate.evidence_sha256,
    )
    .sort((left, right) => left.byte_offset - right.byte_offset);
  let expectedOffset = start;
  const blocks = evidence.map((candidate) => {
    if (candidate.byte_offset !== expectedOffset) {
      throw new Error("part_block_evidence_incomplete");
    }
    expectedOffset += candidate.byte_length;
    return {
      byteLength: candidate.byte_length,
      sha256: candidate.evidence_sha256!,
    };
  });
  if (!blocks.length || expectedOffset !== end) {
    throw new Error("part_block_evidence_incomplete");
  }
  return { blocks, sha256: null };
}

function updateItem(
  fileId: string,
  values: Partial<BrowserQueueItem>,
): BrowserQueueItem | undefined {
  const item = items.value.find((candidate) => candidate.file_id === fileId);
  if (item) Object.assign(item, values);
  return item;
}

function requiredOrderEntryId(item: BrowserQueueItem): string {
  if (!item.orderEntryId) throw new Error("download_order_entry_missing");
  return item.orderEntryId;
}

async function schedulerLimit(): Promise<number> {
  const config = await configApi.getBrowserDownloadQueueConfig();
  return getBrowserDownloadQueueConcurrency(config.data);
}

async function directoryPermission(
  root: FileSystemDirectoryHandle,
): Promise<boolean> {
  const permissionHandle = root as FileSystemDirectoryHandle & {
    queryPermission?: (options: {
      mode: "readwrite";
    }) => Promise<PermissionState>;
  };
  return (
    (await permissionHandle.queryPermission?.({ mode: "readwrite" })) ===
    "granted"
  );
}

async function createOrder(
  manifest: DownloadManifestResponse,
  mode: "standard" | "enhanced",
) {
  const orders = useDownloadOrdersStore();
  const order = await orders.create(manifest.id, mode);
  sessionId.value = order.id;
  return { order, orders };
}

async function runStandard(
  item: BrowserQueueItem,
  orderId: string,
): Promise<void> {
  const orders = useDownloadOrdersStore();
  let handedToBrowser = false;
  try {
    const orderEntryId = requiredOrderEntryId(item);
    const attempt = await orders.claimAttempt(orderId, orderEntryId);
    if (!item.entry) throw new Error("download_plan_entry_missing");
    handOffNativeDownload(item.entry);
    handedToBrowser = true;
    updateItem(item.file_id, { status: "handed_to_browser" });
    await orders.observe(orderId, orderEntryId, attempt.id, 0);
    // Browser-owned downloads have no callback for completion, persistence or
    // cancellation. Close the claim so the entry can be started explicitly
    // again, while retaining the handoff as an unknown local outcome.
    await orders.finish(orderId, orderEntryId, attempt.id, "failed", {
      errorCode: "native_browser_outcome_unknown",
    });
    updateItem(item.file_id, { status: "browser_outcome_unknown" });
  } catch (error) {
    updateItem(item.file_id, {
      status: handedToBrowser ? "browser_outcome_unknown" : "failed",
    });
    console.error("[ZockArchive] Native download handoff failed", error);
  }
}

async function runEnhanced(
  item: BrowserQueueItem,
  orderId: string,
  root: FileSystemDirectoryHandle,
): Promise<void> {
  const orders = useDownloadOrdersStore();
  const operation = {
    controller: new AbortController(),
    reason: null as "pause" | "cancel" | "timeout" | null,
  };
  operations.set(item.file_id, operation);
  const timeout = createEnhancedInactivityTimeout(() => {
    operation.reason = "timeout";
    operation.controller.abort();
  });
  let attemptId: string | null = null;
  try {
    const orderEntryId = requiredOrderEntryId(item);
    const attempt = await orders.claimAttempt(orderId, orderEntryId);
    attemptId = attempt.id;
    updateItem(item.file_id, { status: "downloading" });
    const known = await getCommittedPart(orderId, item.file_id);
    if (
      item.entry &&
      known &&
      (await validateCommittedPart(
        root,
        item.entry,
        integrityForEntry(activeManifest!, item.entry),
      ))
    ) {
      await orders.finish(orderId, orderEntryId, attemptId, "completed", {
        durable: true,
        verified: true,
      });
      updateItem(item.file_id, {
        observedBytes: item.size,
        status: "verified",
      });
      return;
    }
    if (!item.entry) throw new Error("download_plan_entry_missing");
    const result = await downloadEnhancedPart(
      root,
      orderId,
      item.entry,
      item.snapshot,
      integrityForEntry(activeManifest!, item.entry),
      operation.controller.signal,
      (observedBytes) => {
        updateItem(item.file_id, { observedBytes });
        timeout.refresh();
        void orders
          .observe(orderId, orderEntryId, attemptId!, observedBytes)
          .catch((error) => {
            console.error(
              "[ZockArchive] Could not persist enhanced progress",
              error,
            );
          });
      },
    );
    await orders.finish(orderId, orderEntryId, attemptId, "completed", {
      durable: result.durableBytes === item.size,
      verified: result.verified,
    });
    updateItem(item.file_id, {
      status: result.verified ? "verified" : "committed",
    });
  } catch (error) {
    const reason =
      operation.reason === "pause" || operation.reason === "cancel"
        ? operation.reason
        : "failed";
    try {
      if (attemptId)
        await orders.finish(
          orderId,
          requiredOrderEntryId(item),
          attemptId,
          reason === "cancel" ? "cancelled" : "failed",
          {
            errorCode:
              error instanceof Error
                ? error.message.slice(0, 64)
                : "enhanced_download_failed",
          },
        );
    } catch (finishError) {
      console.error(
        "[ZockArchive] Could not close enhanced download attempt",
        finishError,
      );
    }
    updateItem(item.file_id, {
      status:
        reason === "pause"
          ? "paused"
          : reason === "cancel"
            ? "cancelled"
            : "failed",
    });
  } finally {
    timeout.clear();
    operations.delete(item.file_id);
  }
}

function schedule(
  entries: BrowserQueueItem[],
  limit: number,
  run: (item: BrowserQueueItem) => Promise<void>,
): void {
  const scheduler = new DownloadScheduler(limit, run);
  scheduler.add(entries);
}

export function useBrowserDownloadQueue() {
  const queued = computed(() =>
    items.value.filter((item) => item.status === "queued"),
  );

  async function pickEnhancedDirectory() {
    const picker = getEnhancedDirectoryPicker();
    if (!picker) throw new Error("enhanced_directory_picker_unavailable");
    return picker({ mode: "readwrite" });
  }

  async function start(manifest: DownloadManifestResponse): Promise<boolean> {
    const entries = planEntries(manifest);
    if (!entries.length || starting.value) return false;
    starting.value = true;
    try {
      const { order } = await createOrder(manifest, "standard");
      activeManifest = manifest;
      items.value = planEntries(manifest).map((entry) =>
        itemForEntry(manifest, entry, orderEntryForPlan(order, entry)),
      );
      schedule(items.value, await schedulerLimit(), (item) =>
        runStandard(item, order.id),
      );
      return true;
    } finally {
      starting.value = false;
    }
  }

  async function startEnhanced(
    manifest: DownloadManifestResponse,
    selectedRoot?: FileSystemDirectoryHandle | null,
  ): Promise<boolean> {
    if (starting.value) return false;
    const root = selectedRoot ?? (await pickEnhancedDirectory());
    if (!root || !(await directoryPermission(root))) {
      throw new Error("enhanced_directory_permission_required");
    }
    const entries = planEntries(manifest);
    if (!entries.length) return false;
    starting.value = true;
    try {
      const { order } = await createOrder(manifest, "enhanced");
      activeManifest = manifest;
      enhancedRoot = root;
      await saveOrderRoot(order.id, root);
      items.value = planEntries(manifest).map((entry) =>
        itemForEntry(manifest, entry, orderEntryForPlan(order, entry)),
      );
      schedule(items.value, await schedulerLimit(), (item) =>
        runEnhanced(item, order.id, root),
      );
      return true;
    } finally {
      starting.value = false;
    }
  }

  async function retryOrderEntry(
    order: DownloadOrderResponse,
    orderEntry: DownloadOrderEntryResponse,
  ): Promise<boolean> {
    if (starting.value) return false;
    // The picker must start from the user's retry click, before the manifest
    // request can consume the browser activation.
    const selectedRoot =
      order.mode === "enhanced"
        ? pickEnhancedDirectory()
        : Promise.resolve(null);
    starting.value = true;
    try {
      const response = await api.get<DownloadManifestResponse>(
        `/download-manifests/${order.manifest_id}`,
      );
      const manifest = response.data;
      const entry = planEntries(manifest).find(
        (candidate) => candidate.entry_id === orderEntry.plan_entry_id,
      );
      if (!entry) throw new Error("download_order_entry_missing_from_manifest");
      const item = itemForEntry(manifest, entry, orderEntry);
      const index = items.value.findIndex(
        (candidate) => candidate.file_id === item.file_id,
      );
      if (index === -1) items.value.push(item);
      else items.value.splice(index, 1, item);
      activeManifest = manifest;
      sessionId.value = order.id;

      if (order.mode === "enhanced") {
        const root = await selectedRoot;
        if (!root || !(await directoryPermission(root))) {
          throw new Error("enhanced_directory_permission_required");
        }
        enhancedRoot = root;
        await saveOrderRoot(order.id, root);
        schedule([item], await schedulerLimit(), (candidate) =>
          runEnhanced(candidate, order.id, root),
        );
      } else {
        schedule([item], await schedulerLimit(), (candidate) =>
          runStandard(candidate, order.id),
        );
      }
      return true;
    } finally {
      starting.value = false;
    }
  }

  async function resume(fileId: string): Promise<boolean> {
    const item = items.value.find((candidate) => candidate.file_id === fileId);
    const orderId = sessionId.value;
    if (!item || !orderId || !enhancedRoot) return false;
    updateItem(fileId, { status: "queued" });
    schedule([item], await schedulerLimit(), (entry) =>
      runEnhanced(entry, orderId, enhancedRoot!),
    );
    return true;
  }

  async function resumeSession(
    orderId: string,
    _memberId?: string | null,
    _restartFromZero = false,
  ): Promise<boolean> {
    const root = await getOrderRoot(orderId);
    if (!root || !(await directoryPermission(root))) return false;
    enhancedRoot = root;
    sessionId.value = orderId;
    const pending = items.value.filter((item) =>
      ["paused", "failed", "queued"].includes(item.status),
    );
    if (!pending.length) return false;
    schedule(pending, await schedulerLimit(), (entry) =>
      runEnhanced(entry, orderId, root),
    );
    return true;
  }

  async function restart(fileId: string): Promise<boolean> {
    const item = items.value.find((candidate) => candidate.file_id === fileId);
    if (!item) return false;
    updateItem(fileId, { status: "queued", observedBytes: 0 });
    return resume(fileId);
  }

  function pause(fileId: string): void {
    const operation = operations.get(fileId);
    if (operation) {
      operation.reason = "pause";
      operation.controller.abort();
    }
  }

  function cancel(fileId: string): void {
    const operation = operations.get(fileId);
    if (operation) {
      operation.reason = "cancel";
      operation.controller.abort();
    } else updateItem(fileId, { status: "cancelled" });
  }

  function cancelOrderEntry(
    order: DownloadOrderResponse,
    orderEntry: DownloadOrderEntryResponse,
  ): boolean {
    if (sessionId.value !== order.id) return false;
    const item = items.value.find(
      (candidate) => candidate.entry?.ordinal === orderEntry.ordinal,
    );
    if (!item) return false;
    cancel(item.file_id);
    return true;
  }

  async function reconstruct(destination: string): Promise<boolean> {
    const manifest = activeManifest;
    const root = enhancedRoot;
    const orderId = sessionId.value;
    if (!manifest || !root || !orderId) return false;
    const source = manifest.members.find(
      (member) => member.destination === destination,
    );
    const entries = planEntries(manifest).filter(
      (entry) =>
        entry.destination === destination && entry.kind === "transfer_part",
    );
    if (!source || !entries.length) return false;
    await reconstructOriginal(root, orderId, entries, source.sha256);
    return true;
  }

  function clearTerminal(fileIds: string[]): void {
    const identifiers = new Set(fileIds);
    items.value = items.value.filter((item) => !identifiers.has(item.file_id));
  }

  return {
    items,
    queued,
    sessionId,
    starting,
    start,
    pickEnhancedDirectory,
    startEnhanced,
    retryOrderEntry,
    resume,
    resumeSession,
    restart,
    pause,
    cancel,
    cancelOrderEntry,
    reconstruct,
    clearTerminal,
  };
}

export { getBrowserDownloadQueueConcurrency } from "./config";
