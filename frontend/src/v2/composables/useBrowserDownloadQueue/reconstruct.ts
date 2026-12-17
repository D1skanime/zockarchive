import type { DownloadManifestPlanEntrySchema } from "@/__generated__";
import { hashFile, openFile, physicalDestination } from "./enhancedParts";
import { removeCommittedPart } from "./localJournal";

interface ReconstructionResult {
  output: string;
  copiedBytes: number;
}

/** Stream committed raw parts into a distinct temporary output before replacement. */
export async function reconstructOriginal(
  root: FileSystemDirectoryHandle,
  orderId: string,
  entries: DownloadManifestPlanEntrySchema[],
  originalSha256: string,
): Promise<ReconstructionResult> {
  const ordered = [...entries].sort(
    (left, right) => left.ordinal - right.ordinal,
  );
  const [first] = ordered;
  if (!first) throw new Error("reconstruction_entries_missing");
  const temporaryDestination = `${first.destination}.za-reconstructing`;
  const output = await openFile(root, temporaryDestination);
  const writable = await output.createWritable();
  let copiedBytes = 0;
  try {
    for (const entry of ordered) {
      const source = await (
        await openFile(root, physicalDestination(entry), false)
      ).getFile();
      if (source.size !== entry.byte_length)
        throw new Error("committed_part_missing");
      const reader = source.stream().getReader();
      try {
        while (true) {
          const read = await reader.read();
          if (read.done) break;
          await writable.write(read.value as Uint8Array<ArrayBuffer>);
          copiedBytes += read.value.byteLength;
        }
      } finally {
        reader.releaseLock();
      }
    }
    await writable.close();
  } catch (error) {
    try {
      await writable.close();
    } catch {
      // Keep the source parts. The temporary output is deliberately separate.
    }
    throw error;
  }

  const temporary = await output.getFile();
  if (
    (await hashFile(temporary)).toLowerCase() !== originalSha256.toLowerCase()
  ) {
    throw new Error("reconstruction_checksum_mismatch");
  }
  const final = await openFile(root, first.destination);
  const finalWriter = await final.createWritable();
  const reader = temporary.stream().getReader();
  try {
    while (true) {
      const read = await reader.read();
      if (read.done) break;
      await finalWriter.write(read.value as Uint8Array<ArrayBuffer>);
    }
    await finalWriter.close();
  } catch (error) {
    try {
      await finalWriter.close();
    } catch {
      // Retain the committed parts if the final write cannot be closed.
    }
    throw error;
  } finally {
    reader.releaseLock();
  }
  if (
    (await hashFile(await final.getFile())).toLowerCase() !==
    originalSha256.toLowerCase()
  ) {
    throw new Error("reconstruction_commit_failed");
  }

  for (const entry of ordered) {
    const destination = physicalDestination(entry);
    const segments = destination.split("/");
    let directory = root;
    for (const segment of segments.slice(0, -1))
      directory = await directory.getDirectoryHandle(segment);
    await directory.removeEntry(segments.at(-1)!);
    await removeCommittedPart(orderId, entry.entry_id);
  }
  const temporarySegments = temporaryDestination.split("/");
  let temporaryDirectory = root;
  for (const segment of temporarySegments.slice(0, -1))
    temporaryDirectory = await temporaryDirectory.getDirectoryHandle(segment);
  await temporaryDirectory.removeEntry(temporarySegments.at(-1)!);
  return { output: first.destination, copiedBytes };
}
