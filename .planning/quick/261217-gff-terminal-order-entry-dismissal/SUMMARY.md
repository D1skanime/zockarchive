---
quick_id: 261217-gff
status: complete
---

# Restrict download-entry removal to completed history

## Implementation

The handler now accepts entry dismissal only for its existing terminal order
states: `completed`, `verified`, and `cancelled`. Queued, active, and failed
entries remain part of the active order, so retry and manifest-to-order mapping
remain available. `DownloadOverview` uses the same terminal set to decide
whether to render the removal action. The backend architecture documentation
now records the lifecycle invariant.

## Verification

- Focused `trunk check` passed.
- Targeted Python compilation passed.
- Frontend typecheck and production build passed.
- `git diff --check` passed.
- No tests or test suites ran before Live-UAT.
- Browser inspection was not run: the project's binding browser policy assigns
  that activity to the human Live-UAT.
