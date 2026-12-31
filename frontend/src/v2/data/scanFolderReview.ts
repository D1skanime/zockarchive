import type { FolderDecisionRequest } from "@/__generated__/models/FolderDecisionRequest";
import type { FolderDecisionResult } from "@/__generated__/models/FolderDecisionResult";
import type { FolderReviewInventory } from "@/__generated__/models/FolderReviewInventory";
import type { FolderRevokeRequest } from "@/__generated__/models/FolderRevokeRequest";
import api from "@/v2/data/adapters/legacy/services/api";

export type InventoryQuery = {
  mapping_id: number;
  revision: number;
  scope: string;
  run_id?: string;
  generation?: number;
  advance?: boolean;
  case_cursor?: number;
  work_cursor?: number;
  observation_cursor?: number;
};

export async function getFolderInventory(
  params: InventoryQuery,
  signal?: AbortSignal,
) {
  return (
    await api.get<FolderReviewInventory>("/scan-folder-review/inventory", {
      params,
      signal,
    })
  ).data;
}

export async function postFolderDecision(
  body: FolderDecisionRequest,
  signal?: AbortSignal,
) {
  return (
    await api.post<FolderDecisionResult>(
      "/scan-folder-review/decisions",
      body,
      { signal },
    )
  ).data;
}

export async function revokeFolderDecision(
  id: number,
  body: FolderRevokeRequest,
  signal?: AbortSignal,
) {
  return (
    await api.post<FolderDecisionResult>(
      `/scan-folder-review/decisions/${id}/revoke`,
      body,
      { signal },
    )
  ).data;
}
