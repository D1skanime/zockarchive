import axios from "axios";

const staleDetails = new Set([
  "catalog_generation_changed",
  "catalog_revision_changed",
  "identity_conflict_changed",
  "invalid_or_stale_catalog_cursor",
  "invalid_or_stale_contribution_cursor",
  "invalid_or_stale_conflict_cursor",
  "invalid_or_stale_identity_cursor",
  "selection_changed",
  "selection_generation_changed",
  "selection_membership_changed",
  "selection_authority_changed",
  "evidence_generation_changed",
  "evidence_revision_changed",
  "evidence_review_changed",
  "invalid_or_stale_evidence_cursor",
]);

export function communityErrorKey(cause: unknown): string {
  if (axios.isAxiosError(cause) && cause.response?.status === 409) {
    const detail: unknown = cause.response.data?.detail;
    if (detail === "selection_quota_exceeded")
      return "community.selection-quota";
    if (detail === "selection_limit_exceeded")
      return "community.selection-limit";
    if (typeof detail === "string" && staleDetails.has(detail))
      return "community.stale";
    if (
      detail === "catalog_title_index_not_ready" ||
      detail === "contribution_provider_index_not_ready" ||
      detail === "identity_conflict_index_not_ready"
    )
      return "intelligence.unavailable";
  }
  return "intelligence.load-error";
}
