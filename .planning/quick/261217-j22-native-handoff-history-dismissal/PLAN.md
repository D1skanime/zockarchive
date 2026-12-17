---
quick_id: 261217-j22
status: in_progress
---

# Allow safe native-handoff history removal

## Goal

Allow an owner to hide a completed server-side native-browser handoff without
claiming local completion, while preventing hidden entries from breaking a
later start of the same immutable manifest.

## Implementation

1. Classify only a closed failed attempt with
   `native_browser_outcome_unknown` as an additionally dismissible history
   entry. Keep queued, active and ordinary retryable failures protected.
2. Restore hidden entries when an existing active order is deliberately reused,
   so every manifest plan entry remains mappable before the queue starts.
3. Mirror the native-handoff rule in the overview, document it, run targeted
   static checks, and inspect the existing Dev runtime on desktop and mobile.
   Do not add or run tests before Live-UAT.
