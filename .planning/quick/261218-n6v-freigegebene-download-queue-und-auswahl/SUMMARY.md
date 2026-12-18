---
quick_id: 261218-n6v
job_id: 261218-2915
phase: 77
status: complete
---

# Summary: approved download queue and selection UI

## Implementation

- Rebuilt the existing persistent-order projection as compact, bounded game
  cards with the approved global ZA primitives. It keeps per-file retry,
  removal, confirmations and the truthful browser-handoff state, and uses
  initials only as the existing-data fallback when no order cover exists.
- Added the persisted platform display name to order responses without a second
  ROM lookup. The view uses a narrow additive contract bridge until the
  deployed OpenAPI generation step refreshes the generated client.
- Added the game, platform and full source total to the selection-dialog head,
  with the selected files and bytes beside its existing queue action.
- Retained the scanner-owned ROM24 legacy classification backfill and deferred
  evidence preparation. Categories and manual overrides remain visible while
  only evidence is pending.
- Updated frontend and backend architecture documentation. No primitive changed,
  so no new Storybook story is required.

## Verification

- Backend Python compilation passed.
- Focused Trunk checks passed.
- Frontend typecheck and production build passed. The build reports pre-existing
  `:deep`, third-party PDF `eval`, and chunk-size warnings.
- No tests or browser automation were run. Root retains authenticated live UAT.
