import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type {
  DownloadManifestResponse,
  DownloadOrderResponse,
} from "@/__generated__";
import {
  getEnhancedDirectoryPicker,
  getAttributedDownloadUrl,
  isEnhancedDownloadSupported,
  createEnhancedInactivityTimeout,
  useBrowserDownloadQueue,
  validateEnhancedResponse,
} from ".";

const {
  getConfig,
  createOrder,
  claimAttempt,
  observeAttempt,
  finishAttempt,
  nativeHandoff,
  getManifest,
} = vi.hoisted(() => ({
  getConfig: vi.fn(),
  createOrder: vi.fn(),
  claimAttempt: vi.fn(),
  observeAttempt: vi.fn(),
  finishAttempt: vi.fn(),
  nativeHandoff: vi.fn(),
  getManifest: vi.fn(),
}));

vi.mock("@/v2/data/adapters/legacy/services/api", () => ({
  default: { get: getManifest },
}));
vi.mock("@/v2/data/adapters/legacy/services/api/config", () => ({
  default: { getBrowserDownloadQueueConfig: getConfig },
}));
vi.mock("@/v2/stores/downloadOrders", () => ({
  useDownloadOrdersStore: () => ({
    create: createOrder,
    claimAttempt,
    observe: observeAttempt,
    finish: finishAttempt,
  }),
}));
vi.mock("./nativeHandoff", () => ({
  handOffNativeDownload: nativeHandoff,
}));
vi.mock("./localJournal", () => ({
  getCommittedPart: vi.fn().mockResolvedValue(null),
  getOrderRoot: vi.fn().mockResolvedValue(null),
  recordCommittedPart: vi.fn().mockResolvedValue(undefined),
  removeCommittedPart: vi.fn().mockResolvedValue(undefined),
  saveOrderRoot: vi.fn().mockResolvedValue(undefined),
}));

const manifest = {
  id: "manifest-a",
  created_at: "2026-09-18T08:00:00Z",
  expires_at: "2026-09-19T08:00:00Z",
  components: [],
  members: ["a", "b", "c"].map((fileId) => ({
    file_id: fileId,
    destination: `files/${fileId}.bin`,
    size: 1,
    sha256: "a".repeat(64),
    snapshot: "snapshot",
    download: `https://example.invalid/${fileId}`,
    evidence_status: "ready",
    prepared_bytes: 1,
  })),
  standard_delivery: {
    download: "https://example.invalid/manifest-a/attachment",
    source_kind: "folder",
  },
  transfer_plan: {
    id: "plan-a",
    revision: "original-file-v2",
    entries: ["a", "b", "c"].map((fileId, ordinal) => ({
      entry_id: `entry-${fileId}`,
      member_id: fileId,
      destination: `files/${fileId}.bin`,
      byte_offset: 0,
      byte_length: 1,
      evidence_sha256: "a".repeat(64),
      kind: "original_companion" as const,
      ordinal,
      source_version_id: `source-${fileId}`,
      download: `https://example.invalid/${fileId}`,
    })),
  },
} satisfies DownloadManifestResponse;

function standardOrder(): DownloadOrderResponse {
  return {
    id: "order-a",
    manifest_id: manifest.id,
    rom_id: 25,
    rom_name: "Diablo IV",
    platform_name: "PC",
    mode: "standard",
    status: "active",
    entries: manifest.transfer_plan!.entries.map((entry) => ({
      id: `order-${entry.entry_id}`,
      plan_entry_id: entry.entry_id,
      ordinal: entry.ordinal,
      destination: entry.destination,
      download_category: "main_game",
      kind: entry.kind,
      part_ordinal: null,
      part_count: null,
      expected_bytes: entry.byte_length,
      status: "queued",
      observed_bytes: 0,
      durable_bytes: 0,
      verified_bytes: 0,
      error_code: null,
      attempts: [],
    })),
  };
}

describe("enhanced browser download protocol", () => {
  it("times out only after an uninterrupted period without activity", () => {
    vi.useFakeTimers();
    const onTimeout = vi.fn();
    const timeout = createEnhancedInactivityTimeout(onTimeout);

    vi.advanceTimersByTime(29_999);
    timeout.refresh();
    vi.advanceTimersByTime(29_999);
    expect(onTimeout).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1);
    expect(onTimeout).toHaveBeenCalledTimes(1);

    timeout.clear();
    vi.useRealTimers();
  });

  it("binds member URLs to the owning transfer item", () => {
    expect(
      getAttributedDownloadUrl("/download?existing=true", "session/a", 7),
    ).toBe("/download?existing=true&transfer_id=session%2Fa&item_id=7");
  });

  it("is capability detected instead of user-agent detected", () => {
    expect(isEnhancedDownloadSupported()).toBe(
      typeof window !== "undefined" &&
        typeof (window as Window & { showDirectoryPicker?: unknown })
          .showDirectoryPicker === "function",
    );
    expect(getEnhancedDirectoryPicker()).toBeTypeOf("undefined");
  });

  it("uses a directory selected by the picker without a second permission gate", async () => {
    const requestPermission = vi
      .fn()
      .mockRejectedValue(
        new DOMException("User activation expired", "NotAllowedError"),
      );
    const root = {
      queryPermission: vi.fn().mockResolvedValue("prompt"),
      requestPermission,
    } as unknown as FileSystemDirectoryHandle;
    const picker = vi.fn().mockResolvedValue(root);
    Object.assign(window, { showDirectoryPicker: picker });

    const queue = useBrowserDownloadQueue();

    await expect(queue.pickEnhancedDirectory()).resolves.toBe(root);
    expect(picker).toHaveBeenCalledWith({ mode: "readwrite" });
    expect(requestPermission).not.toHaveBeenCalled();

    delete (window as Window & { showDirectoryPicker?: unknown })
      .showDirectoryPicker;
  });
  it("reports when the browser has no writable directory picker", async () => {
    const queue = useBrowserDownloadQueue();

    await expect(queue.pickEnhancedDirectory()).rejects.toThrow(
      "enhanced_directory_picker_unavailable",
    );
  });

  it("requires exact 206 content range for resumed responses", () => {
    expect(
      validateEnhancedResponse(
        new Response("bytes", {
          status: 206,
          headers: { "Content-Range": "bytes 4-8/9" },
        }),
        4,
        9,
      ),
    ).toBe(true);
    expect(
      validateEnhancedResponse(
        new Response("bytes", {
          status: 200,
          headers: { "Content-Length": "5" },
        }),
        4,
        9,
      ),
    ).toBe(false);
  });
});

describe("useBrowserDownloadQueue standard mode", () => {
  beforeEach(() => {
    getConfig.mockReset();
    createOrder.mockReset();
    claimAttempt.mockReset();
    observeAttempt.mockReset();
    finishAttempt.mockReset();
    nativeHandoff.mockReset();
    getManifest.mockReset();
    setActivePinia(createPinia());
    getConfig.mockResolvedValue({
      data: { browser_download_queue_concurrency: 2 },
    });
    createOrder.mockResolvedValue({
      id: "order-a",
      entries: manifest.transfer_plan!.entries.map((entry) => ({
        id: `order-${entry.entry_id}`,
        plan_entry_id: entry.entry_id,
      })),
    });
    claimAttempt.mockResolvedValue({ id: "attempt-a" });
    observeAttempt.mockResolvedValue(undefined);
    finishAttempt.mockResolvedValue(undefined);
    getManifest.mockResolvedValue({ data: manifest });
    const queue = useBrowserDownloadQueue();
    queue.items.value = [];
    queue.sessionId.value = null;
  });

  it("hands off one authorized attachment for multiple folder members", async () => {
    const queue = useBrowserDownloadQueue();
    await expect(queue.start(manifest)).resolves.toBe(true);

    expect(nativeHandoff).toHaveBeenCalledTimes(3);
    expect(queue.items.value.map((item) => item.status)).toEqual([
      "browser_outcome_unknown",
      "browser_outcome_unknown",
      "browser_outcome_unknown",
    ]);
    expect(createOrder).toHaveBeenCalledWith(manifest.id, "standard");
  });

  it("hands a genuine single-file source to its original member endpoint", async () => {
    const queue = useBrowserDownloadQueue();
    const singleFileManifest = {
      ...manifest,
      members: [manifest.members[0]],
      transfer_plan: {
        ...manifest.transfer_plan!,
        entries: [manifest.transfer_plan!.entries[0]],
      },
      standard_delivery: {
        ...manifest.standard_delivery!,
        source_kind: "file" as const,
      },
    } satisfies DownloadManifestResponse;

    await expect(queue.start(singleFileManifest)).resolves.toBe(true);

    expect(nativeHandoff).toHaveBeenCalledWith(
      singleFileManifest.transfer_plan!.entries[0],
    );
    expect(queue.items.value).toHaveLength(1);
    expect(queue.items.value[0].status).toBe("browser_outcome_unknown");
  });

  it("keeps a genuine single-file source direct when no attachment is offered", async () => {
    const queue = useBrowserDownloadQueue();
    const singleFileManifest = {
      ...manifest,
      members: [manifest.members[0]],
      transfer_plan: {
        ...manifest.transfer_plan!,
        entries: [manifest.transfer_plan!.entries[0]],
      },
      standard_delivery: null,
    } satisfies DownloadManifestResponse;

    await expect(queue.start(singleFileManifest)).resolves.toBe(true);

    expect(nativeHandoff).toHaveBeenCalledWith(
      singleFileManifest.transfer_plan!.entries[0],
    );
    expect(queue.items.value).toEqual([
      expect.objectContaining({
        file_id: singleFileManifest.transfer_plan!.entries[0].entry_id,
        status: "browser_outcome_unknown",
      }),
    ]);
    expect(createOrder).toHaveBeenCalledWith(manifest.id, "standard");
  });

  it("archives one selected member from a folder source to retain its path", async () => {
    const queue = useBrowserDownloadQueue();
    const folderMemberManifest = {
      ...manifest,
      members: [manifest.members[0]],
      transfer_plan: {
        ...manifest.transfer_plan!,
        entries: [manifest.transfer_plan!.entries[0]],
      },
    } satisfies DownloadManifestResponse;

    await expect(queue.start(folderMemberManifest)).resolves.toBe(true);

    expect(nativeHandoff).toHaveBeenCalledWith(
      folderMemberManifest.transfer_plan!.entries[0],
    );
    expect(queue.items.value).toHaveLength(1);
    expect(queue.items.value[0].destination).toBe("files/a.bin");
  });

  it("does not start an empty selection", async () => {
    const queue = useBrowserDownloadQueue();

    await expect(
      queue.start({
        ...manifest,
        members: [],
        transfer_plan: {
          id: "plan-empty",
          revision: "original-file-v2",
          entries: [],
        },
      }),
    ).resolves.toBe(false);

    expect(nativeHandoff).not.toHaveBeenCalled();
    expect(queue.items.value).toEqual([]);
  });

  it("creates a fresh order instead of treating stale local rows as active", async () => {
    const queue = useBrowserDownloadQueue();
    queue.sessionId.value = "active-session";
    queue.items.value = [
      {
        ...manifest.members[0],
        status: "queued",
      },
    ];

    await expect(queue.start(manifest)).resolves.toBe(true);

    expect(createOrder).toHaveBeenCalledWith(manifest.id, "standard");
    expect(queue.sessionId.value).toBe("order-a");
  });

  it("starts originals from the transfer plan without a legacy attachment", async () => {
    const queue = useBrowserDownloadQueue();

    await expect(
      queue.start({ ...manifest, standard_delivery: null }),
    ).resolves.toBe(true);

    expect(queue.starting.value).toBe(false);
    expect(queue.sessionId.value).toBe("order-a");
    expect(nativeHandoff).toHaveBeenCalledTimes(3);
  });

  it("retries a selected original through its public order entry before native handoff", async () => {
    const queue = useBrowserDownloadQueue();
    const order = standardOrder();

    await expect(queue.retryOrderEntry(order, order.entries[1])).resolves.toBe(
      true,
    );
    await vi.waitFor(() =>
      expect(claimAttempt).toHaveBeenCalledWith(order.id, order.entries[1].id),
    );

    expect(getManifest).toHaveBeenCalledWith(
      `/download-manifests/${manifest.id}`,
    );
    expect(nativeHandoff).toHaveBeenCalledWith(
      manifest.transfer_plan!.entries[1],
    );
    expect(queue.items.value).toEqual([
      expect.objectContaining({
        file_id: manifest.transfer_plan!.entries[1].entry_id,
        orderEntryId: order.entries[1].id,
        status: "browser_outcome_unknown",
      }),
    ]);
  });

  it("propagates a stale manifest error before claiming or handing off a retry", async () => {
    const queue = useBrowserDownloadQueue();
    const order = standardOrder();
    const stale = { response: { status: 409 } };
    getManifest.mockRejectedValue(stale);

    await expect(queue.retryOrderEntry(order, order.entries[0])).rejects.toBe(
      stale,
    );

    expect(claimAttempt).not.toHaveBeenCalled();
    expect(nativeHandoff).not.toHaveBeenCalled();
    expect(queue.starting.value).toBe(false);
  });

  it("forgets a completed session when its final local row is cleared", () => {
    const queue = useBrowserDownloadQueue();
    queue.sessionId.value = "completed-session";
    queue.items.value = [
      {
        ...manifest.members[0],
        status: "verified",
      },
    ];

    queue.clearTerminal(["a"]);

    expect(queue.items.value).toEqual([]);
    expect(queue.sessionId.value).toBe("completed-session");
  });

  it("journals cancellation of an item before it begins downloading", async () => {
    const queue = useBrowserDownloadQueue();
    queue.sessionId.value = "session-a";
    queue.items.value = [
      {
        ...manifest.members[0],
        transferItemId: 1,
        observedBytes: 0,
        status: "queued",
      },
    ];

    await queue.cancel("a");

    expect(queue.items.value[0].status).toBe("cancelled");
    expect(observeAttempt).not.toHaveBeenCalled();
  });

  it("does not resume an enhanced order without its persisted directory", async () => {
    const queue = useBrowserDownloadQueue();

    await expect(
      queue.resumeSession("previous-session", "member-a"),
    ).resolves.toBe(false);
  });

  it("requires granted root permission before enhanced work begins", async () => {
    const requestPermission = vi
      .fn()
      .mockRejectedValue(
        new DOMException("User activation expired", "NotAllowedError"),
      );
    const root = {
      queryPermission: vi.fn().mockResolvedValue("prompt"),
      requestPermission,
    } as unknown as FileSystemDirectoryHandle;

    const queue = useBrowserDownloadQueue();
    await expect(queue.startEnhanced(manifest, root)).rejects.toThrow(
      "enhanced_directory_permission_required",
    );

    expect(requestPermission).not.toHaveBeenCalled();
    expect(createOrder).not.toHaveBeenCalled();
  });
});
