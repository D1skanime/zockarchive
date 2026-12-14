---
status: complete
job_id: 261214-67de
phase_dir: .planning/phases/75-za-standarddownload-unver-nderter-originaldateien-http-wiede
---

# Standard-download order-entry mapping summary

## Result

The review finding was valid: manifest plan-entry IDs were passed to endpoints
that require persisted `DownloadOrderEntry.id` values. Queue construction now
resolves `plan_entry_id` to the order entry, retains the plan identifier for
local queue state, and uses the mapped order-entry ID for claim, observe, and
finish. The targeted retry follows the same mapping.

## Verification

`npm run typecheck`, focused `trunk check --no-fix`, and `git diff --check`
passed. No tests were added, modified, weakened, or run. Browser verification
is intentionally deferred to Root UAT under the project-specific browser rule.

## Documentation

No architecture documentation changed because the public API and download
workflow are unchanged; this restores the existing client-server identifier
contract.
