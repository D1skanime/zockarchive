import type {
  CatalogRemovalRequest,
  CatalogRemovalResponse,
} from "@/__generated__";
import api from "@/services/api";

export async function removeRomsFromCatalog({
  romIds,
  excludeFromFutureScans,
}: {
  romIds: number[];
  excludeFromFutureScans: boolean;
}) {
  const payload: CatalogRemovalRequest = {
    items: romIds.map((romId) => ({
      rom_id: romId,
      exclude_from_future_scans: excludeFromFutureScans,
    })),
  };
  return api.post<CatalogRemovalResponse>("/roms/remove-from-catalog", payload);
}
