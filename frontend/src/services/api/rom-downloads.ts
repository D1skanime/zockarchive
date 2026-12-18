import type { SearchRomSchema, SimpleRomSchema } from "@/__generated__";
import api from "@/services/api";
import { getDownloadPath } from "@/utils";

type SimpleRom = SimpleRomSchema;
type SearchRom = SearchRomSchema;
const DOWNLOAD_CLEANUP_DELAY = 100;
export async function searchRom({
  romId,
  searchTerm,
  searchBy,
  metadataLocale,
}: {
  romId: number;
  searchTerm: string;
  searchBy: string;
  metadataLocale?: string;
}) {
  return api.get<SearchRom[]>("/search/roms", {
    params: {
      rom_id: romId,
      search_term: searchTerm,
      search_by: searchBy,
      metadata_locale: metadataLocale,
    },
  });
}

function triggerFileDownload(href: string) {
  return new Promise<void>((resolve) => {
    const a = document.createElement("a");
    a.href = href;
    a.style.display = "none";

    document.body.appendChild(a);
    a.click();

    setTimeout(() => {
      document.body.removeChild(a);
      resolve();
    }, DOWNLOAD_CLEANUP_DELAY);
  });
}

export async function downloadRom({
  rom,
  fileIDs = [],
}: {
  rom: SimpleRom;
  fileIDs?: number[];
}) {
  return triggerFileDownload(getDownloadPath({ rom, fileIDs }));
}

// A platform/collection selector is expanded server-side into the full ROM
// list, keeping the URL short (an explicit `romIDs` list can overflow the
// browser's URL length limit for large libraries). Pass exactly one selector;
// `romIDs` stays the fallback for ad-hoc multi-selections.
export async function bulkDownloadRoms({
  romIDs,
  platformId,
  collectionId,
  virtualCollectionId,
  smartCollectionId,
  filename,
}: {
  romIDs?: number[];
  platformId?: number;
  collectionId?: number;
  virtualCollectionId?: string;
  smartCollectionId?: number;
  filename?: string;
}) {
  const queryParams = new URLSearchParams();
  if (platformId != null) {
    queryParams.append("platform_id", String(platformId));
  } else if (collectionId != null) {
    queryParams.append("collection_id", String(collectionId));
  } else if (virtualCollectionId != null) {
    queryParams.append("virtual_collection_id", virtualCollectionId);
  } else if (smartCollectionId != null) {
    queryParams.append("smart_collection_id", String(smartCollectionId));
  } else if (romIDs && romIDs.length > 0) {
    queryParams.append("rom_ids", romIDs.join(","));
  } else {
    return;
  }
  if (filename) queryParams.append("filename", filename);

  return triggerFileDownload(`/api/roms/download?${queryParams.toString()}`);
}
