---
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
status: complete
---

# Catalog detail-response localization summary

## Delivered

- The ROM-detail catalog projection now preserves a valid UI locale such as
  `de-DE`; it no longer applies provider language reduction before catalog
  lookup.
- The bounded detail response carries the accepted entry's localized catalog
  description map alongside the effective projection. The overview and editor
  apply one local, catalog, provider resolver for their selected language, so
  an editor language switch can select English catalog text without exposing
  package contents or replacing provider payloads.
- Local descriptions retain priority over catalog entries. Catalog provenance
  is shown through the localized catalog label rather than a provider fallback.
- The metadata-catalog and backend/frontend architecture documentation describe
  the bounded locale map and preserved UI-locale behavior.

## Verification

- Runtime read-only detail-schema projection for DEV ROM 24 returned the
  expected German catalog text for `de-DE` and the expected English catalog
  text for `en-US`, both with `source=catalog`, active `za.fixture` identity,
  and no data mutation.
- `npm run typecheck`, `uv run python -m compileall -q` for the changed backend
  modules, scoped `trunk check`, and `git diff --check` passed.
- No test suite, browser automation, deployment, catalog activation, or
  personal-data mutation was run.

## Root-UAT follow-up

1. Keep snapshot generation 2 active and open ROM 24 with its accepted
   `za.fixture` link.
2. In the overview, verify the original German ZA fixture text and catalog
   provenance. In the description editor select `en-US` and verify the original
   English ZA fixture text and the same catalog provenance.
3. Save a local German text, confirm Manual provenance wins, then clear it and
   confirm the German catalog text returns immediately without reload.
4. Tombstone field effect and the explicit ambiguity/rejection flow remain
   separate open Root-UAT checks.
