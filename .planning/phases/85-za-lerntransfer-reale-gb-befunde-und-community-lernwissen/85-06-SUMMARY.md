---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
plan: 06
subsystem: metadata-catalog
tags: [catalog, curation, export, learning-evidence, v2]
requires:
  - plan: 85-02
    provides: personal-over-community learning precedence
  - plan: 85-04
    provides: provider-specific manual authority
  - plan: 85-05
    provides: schema-2 community evidence DTOs and staging
provides:
  - schema-2 rights-reviewed local catalog exports
  - portable curation allow-list for identities, provider references, and evidence
  - operator-visible catalog, precedence, revocation, and publication boundaries
affects: [catalog-import, catalog-curation, metadata-learning]
verification:
  - focused Python compileall
  - frontend typecheck and production build
  - locale parity and sorting checks
  - focused trunk check and git diff --check
---

# Phase 85 Plan 06 Summary

## Delivered

- Local curation exports now explicitly select schema 2 while fixture and
  generic exporter callers retain their existing schema default.
- The curation projector has a portable allow-list. It exports only
  rights-confirmed display identity, platform key, aliases, identifiers,
  localized descriptions, and declarative learning evidence. Unknown fields,
  unreviewed fields, local mappings, and implicit confirmations remain out of
  the package.
- Portable learning evidence is decoded through the existing strict schema-2
  DTO. Original-context values cannot carry absolute, Windows drive-qualified,
  or UNC paths. The export contains references only, never media bytes, ORM
  state, ROM/user IDs, private paths, provider payloads, or executable model
  state.
- The Metadata Sources and personal-learning-link settings surfaces now explain
  staged activation and rollback, personal-over-community precedence, local
  revocation, package media boundaries, and the absence of public upload or
  distribution. The new copy is translated in every existing locale.
- The metadata catalog guide records the review, export, signed staging,
  activation, update, rollback, and revocation workflow, including that the
  catalog is not a backup and provider media follows ordinary policy later.

## Verification

- `PYTHONPYCACHEPREFIX=$TMPDIR/za-85-06-pycache uv run python -m compileall ...`
  passed for the changed catalog handler modules and protected catalog contract
  modules.
- `npm run typecheck` and `npm run build` passed. The build retained existing
  warnings for legacy `:deep` selectors, large chunks, and a third-party
  direct `eval` dependency.
- `python3 src/locales/check_i18n_locales.py` and
  `python3 src/locales/check_i18n_sorted.py` passed.
- Focused `trunk check` passed for the changed backend, v2, locale, and
  documentation paths. `git diff --check` passed.
- No tests were written or run. No browser, provider, runtime, database,
  Docker, NAS, deployment, or OpenAPI-generation action was performed.

## Follow-up boundary

The existing frozen response contract exposes generation status and personal
links, not a per-evidence conflict view. The UI therefore describes only the
available generation and revocation state. It does not claim a public
submission service, full backup, media transfer, account system, or automatic
publication.
