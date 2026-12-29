---
phase: quick
plan: 261228-wmh
status: complete
completed: 2026-12-28
---

# Review recovery and reservation fixes

On an enqueue failure the digest now covers the bounded checkpoint facts used by recovery. A missing checkpoint remains unrecoverable, rather than treating the full outbox payload as a recoverable copy. Older mismatched or already acknowledged failures cannot safely be reconstructed from the checkpoint alone.

Apply and undo lock case rows in ascending ID order before checking and changing them. The existing `check_snapshot` already locks the singleton generation before either operation, serializing competing selection workers; explicit case locks also protect the check against concurrent writers that lock these rows. Both operations preserve revision and conflict checks.

Scoped Trunk, Python compilation, frontend typecheck, production build and diff checks passed; no tests were added or run. The local ZA Dev endpoint on port 3100 was opened with external requests blocked, but only the login page was accessible without a saved session. No authenticated browser flow or deployment was performed. Human Dev UAT must exercise reservation, undo and recovery after the central preparation.

The human confirmed `visual_check=false` for this agent: authenticated browser acceptance belongs to the accompanying Dev session. The phase UAT handoff now specifies overlapping selections and an existing recovery case, if available, with no new scans.
