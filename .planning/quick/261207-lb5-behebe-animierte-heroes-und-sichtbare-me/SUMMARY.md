---
id: 261207-lb5
status: complete
type: quick
---

# Animated Heroes and visible provider-media outcomes

## Implementation

- Added a bounded libmagic WebM admission path exclusively for owned Hero media. All other owned visual roles continue through the existing Pillow image validation.
- Preserved media-refresh outcome classifications through direct responses and both media-only and identified scan paths. The v2 snackbar now summarizes added, present, suppressed, duplicate, missing-association, and provider-failure counts in every locale.
- Updated backend and frontend architecture documentation.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed, with existing third-party PDF/eval and CSS `:deep` warnings.
- Scoped `trunk fmt` and `trunk check` passed.
- Locale parity and sort checks passed.
- No tests were added or run, as required before UAT.

## UAT handoff

- Upload and select a real WebM Hero, reload the game detail, and confirm silent animated playback.
- Run a media-only refresh with representative outcomes and confirm the localized snackbar summary.
- Confirm a metadata-only refresh does not add provider media.

No browser harness or browser inspection was run, following the project-specific pre-UAT rule.
