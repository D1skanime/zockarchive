---
id: 261207-ky4
status: complete
date: 2026-12-07
---

# Extract Phase 62 additions below legacy file baselines

## Result

The ROM endpoint now delegates ScreenScraper provider selection, exact-title
validation, and provider detach cleanup to a focused metadata helper. The ROM
API facade delegates provider-media refresh transport to its dedicated module.
The refresh dialog uses one action-label helper for its header and submit
button.

## Verification

- `npm run typecheck` passed.
- Scoped `trunk fmt` and `trunk check --no-fix` passed for the five changed
  production files.
- No tests were added, changed, or run before live UAT.

## Line-count evidence

| File | Required maximum | Final lines |
| --- | ---: | ---: |
| `backend/endpoints/roms/__init__.py` | 2220 | 2220 |
| `frontend/src/services/api/rom.ts` | 1040 | 1025 |
| `frontend/src/v2/components/Dialogs/RefreshMetadataDialog.vue` | 874 | 872 |

## Decisions

- Kept the legacy `rom.ts` facade stable, so its existing consumers retain the
  `refreshOwnedMedia` API while its provider-specific transport has one owner.
- No architecture-document update was needed because this task only moved
  existing responsibilities without changing routes, persistence, or behavior.

## Deviations from Plan

None. The initial focused helper exposed TypedDict incompatibilities during
scoped Trunk. It was corrected with a `Mapping[str, object]` boundary and an
explicit `SSRom` cast for the intentional empty selection result.
