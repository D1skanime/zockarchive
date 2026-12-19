---
quick_id: 261218-n6v
job_id: 261218-2915
phase: 77
scope: approved-download-queue-selection-and-rom24
---

# Approved download queue and selection UI

## Goal

Implement the now approved compact queue and selection layout using existing ZA
primitives, while keeping the persistent queue contract and the scanner-owned
ROM24 preparation path intact.

## Steps

1. Extend the existing download-order projection with the already persisted
   platform display name. The frontend uses a local additive bridge until the
   generated API client is refreshed by the deployed schema workflow.
2. Recompose `DownloadOverview` from `ZACard`, `ZAList`, `ZAListItem`,
   `ZACollapsible`, `ZATag`, `ZABtn`, `ZAIcon`, and `ZAAvatar`. Preserve the
   existing controller actions, truthful browser-handoff statuses, confirmations
   and history persistence. Use initials as the allowed existing fallback when
   no cover is present.
3. Refine the selection dialog header and footer with the approved game summary
   and selection total, keeping the existing collapsed checkbox groups and the
   860px bounded dialog. Do not add a parallel queue implementation.
4. Confirm the ROM24 backfill keeps scanner categories independent from source
   evidence and document the response projection. Run targeted static
   verification only, with no tests before Root live UAT.

## Documentation decision

`docs/BACKEND_ARCHITECTURE.md` and `docs/FRONTEND_ARCHITECTURE.md` describe
the persistent order and v2 component boundaries but not this response detail.
They will be updated to make the platform projection and compact queue
composition discoverable.
