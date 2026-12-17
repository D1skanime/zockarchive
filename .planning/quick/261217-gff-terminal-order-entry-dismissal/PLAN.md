---
quick_id: 261217-gff
status: complete
---

# Restrict download-entry removal to completed history

## Goal

Prevent an active order from losing queued, active, or retryable failed entries,
which would otherwise make the immutable manifest plan impossible to restart.

## Implementation

1. Reuse the handler's terminal-entry policy to reject removal of every
   non-terminal entry at the authoritative server boundary.
2. Offer the remove action in `DownloadOverview` only for the same terminal
   history states, while retaining the existing confirmation and loading state.
3. Document the lifecycle invariant and run targeted static checks. Browser
   inspection remains assigned to the human Live-UAT by the project policy.
   Do not add or run tests before Live-UAT.
