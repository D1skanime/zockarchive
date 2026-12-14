---
status: complete
job_id: 261214-67de
phase_dir: .planning/phases/75-za-standarddownload-unver-nderter-originaldateien-http-wiede
---

# Correct standard-download order-entry mapping

## Goal

Map every manifest plan entry to its persisted download-order entry before a
browser handoff, then use that order-entry ID for attempt lifecycle calls.

## Steps

1. Resolve `DownloadOrderEntryResponse` by its `plan_entry_id` and reject a
   missing or mismatched mapping before a transfer attempt starts.
2. Preserve the plan entry as local queue identity while using the persisted
   order-entry ID for claim, observation, and completion in both modes and
   single-entry retry.
3. Run typecheck and focused Trunk validation, update quick state and commit.

## Scope

No tests are added or weakened. Browser validation is reserved for Root UAT by
the project browser rule.
