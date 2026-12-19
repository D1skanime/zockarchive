import type { DetailedRomSchema, RomFileSchema } from "@/__generated__";

type CatalogRomPath = Pick<DetailedRomSchema, "full_path" | "fs_name">;
type CatalogFilePath = Pick<RomFileSchema, "full_path" | "file_name">;

function pathParts(path: string): string[] {
  return path.split("/").filter(Boolean);
}

/**
 * Resolve a catalog file to the manifest's game-relative path.
 *
 * Older catalog rows can retain the platform-prefixed ROM path while their
 * files begin with the game directory. Scanner manifests consistently use the
 * game-relative suffix, so detail projections accept both stored path shapes.
 */
export function catalogRelativeFilePath(
  rom: CatalogRomPath,
  file: CatalogFilePath,
): string {
  const fileParts = pathParts(file.full_path);
  for (const root of [rom.full_path, rom.fs_name]) {
    const rootParts = pathParts(root);
    if (
      rootParts.length > 0 &&
      rootParts.every((part, index) => fileParts[index] === part)
    ) {
      return fileParts.slice(rootParts.length).join("/") || file.file_name;
    }
  }
  return file.file_name;
}
