import type { DownloadManifestPlanEntrySchema } from "@/__generated__";

/**
 * A native standard download transfers control to the browser download manager.
 * Only complete original-file entries may cross this boundary. Their local outcome
 * remains unknowable to ZockArchive after the click.
 */
export function handOffNativeDownload(
  entry: DownloadManifestPlanEntrySchema,
): void {
  if (!entry.download) throw new Error("download_entry_unavailable");
  if (entry.kind !== "archive_member" && entry.kind !== "original_companion") {
    throw new Error("native_download_requires_original_file");
  }
  const anchor = document.createElement("a");
  anchor.href = entry.download;
  anchor.download = "";
  anchor.rel = "noopener";
  anchor.style.display = "none";
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
}

/** Raw transfer parts are concatenated in their immutable plan ordinal order. */
export function nativeReconstructionInstructions(
  entries: DownloadManifestPlanEntrySchema[],
): string[] {
  return groupNativeReconstructionParts(entries).flatMap((group) =>
    group.parts.map((part) => part.name),
  );
}

export type NativeReconstructionGroup = {
  destination: string;
  parts: Array<{ ordinal: number; name: string }>;
};

export type NativeReconstructionPart = {
  destination: string;
  ordinal: number;
};

export function groupNativeReconstructionNames(
  parts: NativeReconstructionPart[],
): NativeReconstructionGroup[] {
  const groups = new Map<string, NativeReconstructionGroup>();
  for (const part of parts) {
    const group = groups.get(part.destination) ?? {
      destination: part.destination,
      parts: [],
    };
    group.parts.push({
      ordinal: part.ordinal,
      name: `${part.destination}.part-${String(part.ordinal).padStart(5, "0")}`,
    });
    groups.set(part.destination, group);
  }
  return [...groups.values()].map((group) => ({
    ...group,
    parts: group.parts.sort((left, right) => left.ordinal - right.ordinal),
  }));
}

/** Parts are grouped by original so independent originals are never concatenated. */
export function groupNativeReconstructionParts(
  entries: DownloadManifestPlanEntrySchema[],
): NativeReconstructionGroup[] {
  return groupNativeReconstructionNames(
    entries
      .filter((entry) => entry.kind === "transfer_part")
      .map((entry) => ({
        destination: entry.destination,
        ordinal: entry.ordinal,
      })),
  );
}
