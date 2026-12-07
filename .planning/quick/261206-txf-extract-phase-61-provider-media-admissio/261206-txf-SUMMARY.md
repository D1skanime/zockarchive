---
quick_id: 261206-txf
title: Extract Phase 61 provider-media admission and refresh policy
status: complete
completed: 2026-12-06
---

# Quick Task 261206-txf Summary

The Phase 61 provider-media admission and refresh policy now has one focused
owner while `rom_media.py` continues to provide its established refresh import
surface.

## Changes

- Added `backend/handler/metadata/provider_media_refresh.py` as the sole owner
  of retained-inventory refresh, role-bounded admission, durable-suppression
  filtering, bounded download, and locked publication.
- Kept `ProviderMediaCandidate`, `ProviderMediaFailure`,
  `ProviderMediaOperationError`, normalization, discovery, and persisted
  inventory helpers in `rom_media.py`.
- Re-exported `prepare_provider_media_refresh`,
  `refresh_provider_media_inventories`, and `refresh_provider_owned_media` from
  `rom_media.py` after those shared contracts are defined. Existing endpoints
  and scan callers retain their import paths and there is no second resolver,
  scanner, or publication path.
- Documented the boundary in `docs/BACKEND_ARCHITECTURE.md`, including the
  compatibility facade and single-policy-path invariant.

## Verification

- Passed: `trunk check backend/handler/metadata/rom_media.py backend/handler/metadata/provider_media_refresh.py docs/BACKEND_ARCHITECTURE.md`
- Passed: scoped production call-site listing confirms the existing
  `handler.metadata.rom_media` imports remain valid and the new module is the
  only admission/refresh-policy implementation owner.
- Passed: `rom_media.py` has 219 logical lines, below the 450-line limit.
- Passed: `git diff --check`.

No tests, browser tooling, provider calls, development services, databases,
containers, broad validation, deployment, or Git remote actions were run.

## Commit

This atomic quick-task commit records the implementation, architecture update,
summary, and state entry.

## Deviations from Plan

None. Trunk required the intentionally late compatibility-facade import to be
marked as an import-order exception, because importing it earlier would create
a module-initialization cycle.

## Known Stubs

None.

## Self-Check: PASSED

- Confirmed the extracted policy module, compatibility facade, architecture
  update, and quick-task artifacts exist.
- Confirmed scoped Trunk, logical-line, call-site, and whitespace checks passed.
