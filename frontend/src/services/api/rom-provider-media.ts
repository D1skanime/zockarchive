import type { ProviderMediaRefreshResponse } from "@/__generated__";
import api from "@/services/api";

/** Reconcile provider-owned candidates without changing a ROM's placements. */
export async function refreshOwnedMedia({
  romId,
  expectedVersion,
}: {
  romId: number;
  expectedVersion: string;
}) {
  return api.post<ProviderMediaRefreshResponse>(
    `/roms/${romId}/media/refresh`,
    null,
    { params: { expected_version: expectedVersion } },
  );
}
