import { beforeEach, describe, expect, it, vi } from "vitest";
import type { DownloadManifestResponse } from "@/__generated__";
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
  createSession,
  observe,
  getSession,
  cancelSession,
  getManifest,
} = vi.hoisted(() => ({
  getConfig: vi.fn(),
  createSession: vi.fn(),
  observe: vi.fn(),
  getSession: vi.fn(),
  cancelSession: vi.fn(),
  getManifest: vi.fn(),
}));

vi.mock("@/services/api", () => ({ default: { get: getManifest } }));
vi.mock("@/services/api/config", () => ({
  default: { getBrowserDownloadQueueConfig: getConfig },
}));
vi.mock("@/services/api/downloadTransfers", () => ({
  default: {
    create: createSession,
    observe,
    get: getSession,
    cancel: cancelSession,
  },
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
} satisfies DownloadManifestResponse;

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
    createSession.mockReset();
    observe.mockReset();
    getSession.mockReset();
    cancelSession.mockReset();
    getManifest.mockReset();
    getConfig.mockResolvedValue({
      data: { browser_download_queue_concurrency: 2 },
    });
    createSession.mockResolvedValue({
      data: {
        id: "session-a",
        items: [
          { id: 1, manifest_member_id: "a" },
          { id: 2, manifest_member_id: "b" },
          { id: 3, manifest_member_id: "c" },
        ],
      },
    });
    observe.mockResolvedValue({ data: {} });
  });

  it("hands off one authorized attachment for multiple folder members", async () => {
    const assign = vi
      .spyOn(window.location, "assign")
      .mockImplementation(() => {});

    const queue = useBrowserDownloadQueue();
    await expect(queue.start(manifest)).resolves.toBe(true);

    expect(assign).toHaveBeenCalledOnce();
    expect(assign).toHaveBeenCalledWith(manifest.standard_delivery!.download);
    expect(queue.items.value.map((item) => item.status)).toEqual([
      "handed_to_browser",
      "handed_to_browser",
      "handed_to_browser",
    ]);
    expect(createSession).not.toHaveBeenCalled();
    expect(observe).not.toHaveBeenCalled();
    assign.mockRestore();
  });

  it("hands a genuine single-file source to its original member endpoint", async () => {
    const assign = vi
      .spyOn(window.location, "assign")
      .mockImplementation(() => {});
    const queue = useBrowserDownloadQueue();
    const singleFileManifest = {
      ...manifest,
      members: [manifest.members[0]],
      standard_delivery: {
        ...manifest.standard_delivery!,
        source_kind: "file" as const,
      },
    } satisfies DownloadManifestResponse;

    await expect(queue.start(singleFileManifest)).resolves.toBe(true);

    expect(assign).toHaveBeenCalledWith(manifest.members[0].download);
    expect(queue.items.value).toHaveLength(1);
    expect(queue.items.value[0].status).toBe("handed_to_browser");
    assign.mockRestore();
  });

  it("keeps a genuine single-file source direct when no attachment is offered", async () => {
    const assign = vi
      .spyOn(window.location, "assign")
      .mockImplementation(() => {});
    const queue = useBrowserDownloadQueue();
    const singleFileManifest = {
      ...manifest,
      members: [manifest.members[0]],
      standard_delivery: null,
    } satisfies DownloadManifestResponse;

    await expect(queue.start(singleFileManifest)).resolves.toBe(true);

    expect(assign).toHaveBeenCalledWith(manifest.members[0].download);
    expect(queue.items.value).toEqual([
      expect.objectContaining({
        file_id: manifest.members[0].file_id,
        status: "handed_to_browser",
      }),
    ]);
    expect(createSession).not.toHaveBeenCalled();
    assign.mockRestore();
  });

  it("archives one selected member from a folder source to retain its path", async () => {
    const assign = vi
      .spyOn(window.location, "assign")
      .mockImplementation(() => {});
    const queue = useBrowserDownloadQueue();
    const folderMemberManifest = {
      ...manifest,
      members: [manifest.members[0]],
    } satisfies DownloadManifestResponse;

    await expect(queue.start(folderMemberManifest)).resolves.toBe(true);

    expect(assign).toHaveBeenCalledWith(manifest.standard_delivery!.download);
    expect(queue.items.value).toHaveLength(1);
    expect(queue.items.value[0].destination).toBe("files/a.bin");
    assign.mockRestore();
  });

  it("does not start an empty selection", async () => {
    const assign = vi
      .spyOn(window.location, "assign")
      .mockImplementation(() => {});
    const queue = useBrowserDownloadQueue();

    await expect(queue.start({ ...manifest, members: [] })).resolves.toBe(
      false,
    );

    expect(assign).not.toHaveBeenCalled();
    expect(queue.items.value).toEqual([]);
    assign.mockRestore();
  });

  it("does not start a parallel manifest while a shared queue is active", async () => {
    const queue = useBrowserDownloadQueue();
    queue.sessionId.value = "active-session";
    queue.items.value = [
      {
        ...manifest.members[0],
        status: "queued",
      },
    ];

    await expect(queue.start(manifest)).resolves.toBe(false);

    expect(getConfig).not.toHaveBeenCalled();
    expect(createSession).not.toHaveBeenCalled();
    expect(queue.sessionId.value).toBe("active-session");
    expect(queue.items.value[0].status).toBe("queued");
  });

  it("refuses an attachment-less compatibility response without changing queue state", async () => {
    const queue = useBrowserDownloadQueue();

    await expect(
      queue.start({ ...manifest, standard_delivery: null }),
    ).resolves.toBe(false);

    expect(queue.starting.value).toBe(false);
    expect(queue.sessionId.value).toBeNull();
    expect(queue.items.value).toEqual([]);
    expect(createSession).not.toHaveBeenCalled();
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
    expect(queue.sessionId.value).toBeNull();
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
    expect(observe).toHaveBeenCalledWith("session-a", 1, {
      event_type: "cancel",
      observed_bytes: 0,
    });
  });

  it("keeps the previous session untouched when its manifest has expired", async () => {
    const picker = vi.fn().mockResolvedValue({
      queryPermission: vi.fn().mockResolvedValue("granted"),
      requestPermission: vi.fn(),
    });
    Object.assign(window, { showDirectoryPicker: picker });
    getSession.mockResolvedValue({
      data: { mode: "enhanced", status: "active" },
    });
    getManifest.mockRejectedValue(new Error("manifest_expired"));

    const queue = useBrowserDownloadQueue();

    await expect(
      queue.resumeSession("previous-session", "member-a"),
    ).rejects.toThrow("manifest_expired");
    expect(cancelSession).not.toHaveBeenCalled();

    delete (window as Window & { showDirectoryPicker?: unknown })
      .showDirectoryPicker;
  });

  it("writes nested files without requesting permission on child directories", async () => {
    const requestPermission = vi
      .fn()
      .mockRejectedValue(
        new DOMException("User activation expired", "NotAllowedError"),
      );
    const file = {
      getFile: vi.fn().mockResolvedValue(new File([], "a.bin")),
    } as unknown as FileSystemFileHandle;
    const child = {
      queryPermission: vi.fn().mockResolvedValue("prompt"),
      requestPermission,
      getFileHandle: vi.fn().mockResolvedValue(file),
    } as unknown as FileSystemDirectoryHandle;
    const root = {
      getDirectoryHandle: vi.fn().mockResolvedValue(child),
    } as unknown as FileSystemDirectoryHandle;
    createSession.mockResolvedValue({
      data: {
        id: "session-nested",
        items: [{ id: 1, manifest_member_id: "nested" }],
      },
    });
    const nestedManifest = {
      ...manifest,
      members: [
        {
          file_id: "nested",
          destination: "files/a.bin",
          size: 0,
          sha256:
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
          snapshot: "snapshot",
          download: "https://example.invalid/nested",
          evidence_status: "ready",
          prepared_bytes: 0,
        },
      ],
    } satisfies DownloadManifestResponse;

    const queue = useBrowserDownloadQueue();
    await expect(queue.startEnhanced(nestedManifest, root)).resolves.toBe(true);

    expect(requestPermission).not.toHaveBeenCalled();
    expect(queue.items.value[0].status).toBe("verified");
  });
});
