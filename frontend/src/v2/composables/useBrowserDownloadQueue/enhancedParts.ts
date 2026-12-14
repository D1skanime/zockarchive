import type { DownloadManifestPlanEntrySchema } from "@/__generated__";
import { validateDownloadDestination } from "@/v2/utils/downloadManifestPath";
import { createStreamingHasher } from "./hashWorker";
import {
  localPartKey,
  recordCommittedPart,
  type CommittedPart,
} from "./localJournal";

export interface EnhancedPartResult {
  durableBytes: number;
  verified: boolean;
  physicalDestination: string;
}

function physicalDestination(entry: DownloadManifestPlanEntrySchema): string {
  return entry.kind === "transfer_part"
    ? `${entry.destination}.part-${String(entry.ordinal).padStart(5, "0")}`
    : entry.destination;
}

async function openFile(
  root: FileSystemDirectoryHandle,
  destination: string,
  create = true,
): Promise<FileSystemFileHandle> {
  const segments = validateDownloadDestination(destination);
  if (!segments) throw new Error("unsafe_destination");
  let directory = root;
  for (const segment of segments.slice(0, -1)) {
    directory = await directory.getDirectoryHandle(segment, { create });
  }
  return directory.getFileHandle(segments.at(-1)!, { create });
}

async function hashFile(file: File): Promise<string> {
  const hasher = createStreamingHasher();
  await hasher.reset();
  const reader = file.stream().getReader();
  try {
    while (true) {
      const read = await reader.read();
      if (read.done) break;
      await hasher.update(read.value);
    }
    return hasher.digest();
  } finally {
    reader.releaseLock();
    hasher.close();
  }
}

export async function validateCommittedPart(
  root: FileSystemDirectoryHandle,
  entry: DownloadManifestPlanEntrySchema,
  expectedSha256: string | null,
): Promise<boolean> {
  try {
    const file = await (
      await openFile(root, physicalDestination(entry), false)
    ).getFile();
    if (file.size !== entry.byte_length) return false;
    if (!expectedSha256) return true;
    return (
      (await hashFile(file)).toLowerCase() === expectedSha256.toLowerCase()
    );
  } catch {
    return false;
  }
}

export async function downloadEnhancedPart(
  root: FileSystemDirectoryHandle,
  orderId: string,
  entry: DownloadManifestPlanEntrySchema,
  snapshot: string,
  signal: AbortSignal,
  onObserved: (bytes: number) => void,
): Promise<EnhancedPartResult> {
  if (!entry.download) throw new Error("download_entry_unavailable");
  const destination = physicalDestination(entry);
  const handle = await openFile(root, destination);
  let writable: FileSystemWritableFileStream | null = null;
  let reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  const hasher = createStreamingHasher();
  try {
    const response = await fetch(entry.download, {
      credentials: "same-origin",
      signal,
      headers: { "If-Match": snapshot },
    });
    if (!response.ok || !response.body) {
      throw new Error(
        response.status === 412 ? "source_changed" : "part_fetch_failed",
      );
    }
    writable = await handle.createWritable();
    await hasher.reset();
    reader = response.body.getReader();
    let received = 0;
    while (true) {
      const read = await reader.read();
      if (read.done) break;
      if (signal.aborted) throw new Error("download_aborted");
      await writable.write(read.value as Uint8Array<ArrayBuffer>);
      await hasher.update(read.value);
      received += read.value.byteLength;
      onObserved(received);
    }
    if (received !== entry.byte_length) throw new Error("part_size_mismatch");
    const digest = await hasher.digest();
    await writable.close();
    writable = null;

    // Close then reopen before journaling. A completed HTTP stream alone is
    // not a local commit acknowledgement from the File System Access API.
    const persisted = await handle.getFile();
    if (persisted.size !== entry.byte_length)
      throw new Error("part_commit_failed");
    const expected = entry.evidence_sha256 ?? null;
    if (expected && digest.toLowerCase() !== expected.toLowerCase()) {
      throw new Error("checksum_mismatch");
    }
    const committed: CommittedPart = {
      key: localPartKey(orderId, entry.entry_id),
      orderId,
      entryId: entry.entry_id,
      destination,
      expectedBytes: entry.byte_length,
      expectedSha256: expected,
      committedAt: Date.now(),
    };
    await recordCommittedPart(committed);
    return {
      durableBytes: persisted.size,
      verified: expected !== null,
      physicalDestination: destination,
    };
  } finally {
    reader?.releaseLock();
    if (writable) {
      try {
        await writable.close();
      } catch {
        // The primary fetch/write error remains actionable to the order.
      }
    }
    hasher.close();
  }
}

export { physicalDestination, openFile, hashFile };
