/** Lightweight display helpers for the persistent download-order projection. */
export function gameInitials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();
}

export function entryFilename(destination: string) {
  return destination.split("/").filter(Boolean).at(-1) ?? destination;
}

export function entryDirectory(destination: string) {
  return destination.split("/").filter(Boolean).slice(0, -1).join(" / ") || "/";
}
