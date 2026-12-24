import { resolveDescription } from "@/v2/composables/useManualDescription";
import type { SearchRom } from "@/v2/data/adapters/legacy/stores/roms";
import type { MatchSearchRom } from "./types";

/** Resolve localized provider previews without changing provider identity data. */
export function matchSearchResults(
  candidates: SearchRom[],
  metadataLocale: string,
): MatchSearchRom[] {
  return candidates.map((candidate) => ({
    ...candidate,
    // When two provider descriptions are present, the detail surface keeps
    // their provenance visible instead of elevating either source to a
    // universal candidate summary.
    summary:
      candidate.ss_id && candidate.steam_id
        ? candidate.summary
        : candidate.ss_id || candidate.steam_id
          ? (resolveDescription({
              steamMetadata: candidate.steam_metadata,
              ssMetadata: candidate.ss_metadata,
              provider: candidate.ss_id ? "screenscraper" : "steam",
              locale: metadataLocale,
            }).text ?? undefined)
          : candidate.summary,
  }));
}
