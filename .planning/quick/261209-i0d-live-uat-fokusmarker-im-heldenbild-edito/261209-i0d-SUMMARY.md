---
quick_id: 261209-i0d-live-uat-fokusmarker-im-heldenbild-editor
status: complete
date: 2026-12-09
scope: hero-focus-preview-marker-layering
---

# Quick Task Summary: Render the Hero focus marker above preview media

The Hero focus preview now isolates its paint stack, places the marker above
the interactive image or WebM layer, and maps the marker through the exact
fitted `object-fit: contain` media rectangle used for pointer conversion.

## Implementation

- Added a local preview stacking context with the media button at layer zero
  and a non-interactive marker at layer one.
- Centralized fitted media geometry for both marker rendering and pointer-to-
  focus conversion, including letterbox insets.
- Resynchronized the fitted geometry with a local `ResizeObserver` so desktop
  and mobile resizes retain the persisted coordinate alignment.
- Strengthened the existing token-only marker outline without new tokens or
  color literals.

## Verification

- `cd frontend && npm run typecheck`: passed.
- `cd frontend && npm run build`: passed. Existing build warnings concern
  unrelated deep selectors, third-party `eval`, and chunk sizes.
- `trunk check frontend/src/v2/components/GameDetails/HeroFocusPreview.vue`:
  passed.
- `git diff --check`: passed.
- No tests or test suites were added, changed, or run before Live UAT.

## Browser UAT

The executor did not start services or create a browser harness. The
coordinating agent made one focused fixture-login attempt against the already
running local page at `127.0.0.1:3100` before the editor walkthrough. The
stack reached its login form but did not establish an authenticated session or
show a visible rejection within the bounded wait. Static/WebM previews and the
protected focus editor were therefore unavailable at desktop and 390px. No
credentials, Dev data, media, or service configuration were changed to work
around that local access limit; the editor walkthrough remains for Live UAT.

## Documentation

Architecture documentation is unchanged. The component retains its existing
editor responsibility, public events, permissions, data flow, and persistence
contract. This correction only makes its internal paint order and fitted
coordinate rendering explicit.

## Deviations from Plan

None.

## Self-Check: PASSED

The production component, Quick Plan, and this Summary exist. Their scoped
diff passes whitespace validation; the commit is recorded below after staging.
