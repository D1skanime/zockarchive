---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
plan: 07
status: complete
wave: 5
---

# Plan 85-07 Summary

## Outcome

Automatic-pending Hero selection now gives genuinely animated, already-owned
media deterministic priority without downloading, refreshing, or treating a
provider's metadata as identity proof. Manual selections and intentional clears
remain authoritative.

## Implementation

- Added a bounded, fail-closed local decoder check for active owned Hero media.
  It accepts a multi-frame Pillow image or the existing libmagic-validated
  Hero-only WebM MIME fact, never a filename, label, provider URL, or provider
  request. Ties and static fallback retain stable media-row ordering.
- Kept the existing automatic-pending state gate unchanged. The preference runs
  only after normal owned-media publication, so it cannot replace manual Hero,
  Logo, cover, screenshot, or background intent and adds no QUICK-scan media
  refresh path.
- Added the existing provider-origin fact to the v2 Media tab when active
  provider-owned media is present. It reuses the established translated
  provenance label and does not alter the frozen API contract, generated types,
  provider identities, or cover selection.
- Documented the publication, decoded-evidence, manual-intent, QUICK-scan, and
  provenance boundaries in the backend architecture guide.

## Inventory and UAT Boundary

Static inspection found locally retained owned visual media, including GIF and
WebP, but no locally provable genuine animated Hero asset. No provider, NAS,
database, Docker, browser, or runtime access was used. Later UAT must publish
or use an already published genuine animated Hero alongside a static Hero and
confirm the pending-only preference plus preservation of a manual selection and
manual clear.

## Verification

- Focused `compileall` passed for all six plan-listed backend modules, with
  bytecode routed to a temporary cache.
- `npm run typecheck` and `npm run build` passed. The build retained existing
  warnings for legacy `:deep`, chunk size, and a dependency's direct `eval`.
- `check_i18n_locales.py` passed. The sorted-locale check reports only the
  parallel Plan 85-06 `settings.json` edits, outside this plan's ownership;
  this plan added no locale key.
- Focused `trunk check` and `git diff --check` passed.

No tests were written or run, as required before live UAT.
