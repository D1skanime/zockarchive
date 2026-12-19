---
quick_id: 261218-lwp
job_id: 261218-2915
phase: 77
status: complete
---

# Summary: handbook projection and queue accessibility

## Implementation

- Unified catalog-to-manifest relative-path resolution for Files and Media so
  legacy `fs_name`-rooted rows project persisted manual assignments correctly.
- Allowed a persisted manual-category PDF to use the existing inline document
  response, without changing its original source bytes.
- Named the top queue link and game-history delete controls for assistive
  technology, kept size values unbreakable, and renamed the unassigned group
  consistently in every locale.
- Updated frontend and backend architecture documentation.

## Verification

- Backend Python compilation passed.
- Frontend typecheck and production build passed.
- Locale parity, locale sorting and whitespace checks passed.
- No tests were added or run. Root retains browser UAT ownership.
