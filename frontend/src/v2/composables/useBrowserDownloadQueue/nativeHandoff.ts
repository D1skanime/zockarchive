import type { DownloadManifestPlanEntrySchema } from "@/__generated__";

/** Native downloads are only handed to the browser. Their local outcome is unknowable. */
export function handOffNativeDownload(
  entry: DownloadManifestPlanEntrySchema,
): void {
  if (!entry.download) throw new Error("download_entry_unavailable");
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
  return [...entries]
    .filter((entry) => entry.kind === "transfer_part")
    .sort((left, right) => left.ordinal - right.ordinal)
    .map(
      (entry) =>
        `${entry.destination}.part-${String(entry.ordinal).padStart(5, "0")}`,
    );
}
