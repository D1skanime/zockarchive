import type { EditorialSelectionFilters } from "@/__generated__";

export function normalizedFilterKey(
  target: string,
  namespace: string,
  filters: EditorialSelectionFilters,
) {
  const dateKey = (value: string | null | undefined) => {
    if (!value) return null;
    const parsed = new Date(value);
    return Number.isNaN(parsed.getTime()) ? value : parsed.toISOString();
  };
  let provider = filters.provider || null;
  if (provider && (target === "contribution" || target === "conflict")) {
    provider = provider.trim().toLowerCase();
    if (provider === "screenscraper") provider = "ss";
  }
  return JSON.stringify([
    target,
    namespace,
    filters.query || null,
    filters.field || null,
    filters.locale || null,
    filters.platform || null,
    filters.platform_missing || false,
    provider,
    filters.status || null,
    filters.missing ?? null,
    filters.kind || null,
    dateKey(filters.since),
    dateKey(filters.until),
    target === "conflict" ? filters.sort || "newest" : null,
    target === "conflict" ? filters.risk || null : null,
  ]);
}
