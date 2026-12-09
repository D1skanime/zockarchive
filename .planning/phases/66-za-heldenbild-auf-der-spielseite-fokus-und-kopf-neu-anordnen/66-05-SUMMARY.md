---
phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen
plan: "05"
subsystem: documentation-and-static-verification
tags: [architecture, hero-media, tokens, typecheck, uat]
requires: [66-04]
provides:
  - Current architecture documentation for persisted Hero focus and the v2 detail layout.
  - Human browser UAT guidance separated by changed and visually preserved behavior.
  - Pre-UAT static verification evidence.
affects: [game-details, owned-media, hero-media]
tech-stack:
  added: []
  patterns:
    - Generated v2 token CSS is rebuilt only from the token source.
    - Nullable serialized focus coordinates remain backwards-compatible for typed clients.
key-files:
  created:
    - .planning/phases/66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen/66-UAT.md
  modified:
    - docs/BACKEND_ARCHITECTURE.md
    - docs/FRONTEND_ARCHITECTURE.md
    - backend/endpoints/responses/rom_media.py
    - frontend/src/__generated__/models/RomOwnedMediaSchema.ts
    - frontend/src/v2/styles/tokens.css
key-decisions:
  - Focus response fields are optional and nullable for clients while writes still require a complete pair or a reset.
  - Human browser UAT is the only visual acceptance step before post-UAT tests and stories.
metrics:
  tasks_completed: 2
  tests_run: 0
  browser_checks: 0
---

# Phase 66 Plan 05: Documentation and Static Verification Summary

Architecture documentation, the human UAT handoff, regenerated Hero tokens, and
the permitted pre-UAT static checks now describe and validate the delivered Hero
focus and game-detail contracts.

## Completed Work

- Documented the owned-Hero focus pair, its protected versioned mutation, reset,
  and the intentionally deferred automatic detector in the backend architecture.
- Replaced obsolete fixed-height and masked-Hero documentation with the measured
  stage, focus-aware image/WebM rendering, local contrast, subdued background,
  two-column desktop detail grid, support rail, tab-row navigation, and mobile
  stacking contracts.
- Added German human browser UAT instructions with separate `Neu/geändert` and
  `Nur umgestellt, muss aussehen wie vorher` lists, including required main vs.
  branch image pairs for layout-preservation checks.
- Regenerated `tokens.css` solely through `npm run build:tokens`.
- Corrected the response schema to express nullable focus fields as optional in
  the generated client contract. This fixes typed existing media fixtures and
  consumers without changing tests or weakening the complete-pair write rule.

## Verification

All commands below were run after the final static correction unless stated
otherwise.

- `cd frontend && npm run build:tokens` passed.
- `cd frontend && npm run typecheck` passed.
- `cd frontend && python3 src/locales/check_i18n_locales.py` passed.
- `cd frontend && python3 src/locales/check_i18n_sorted.py` passed.
- Targeted `trunk check` over the Plan 66 backend, migration, generated contract,
  Game Details, AppNav, documentation, and locale paths passed.
- `cd frontend && npm run build` passed. It retained pre-existing Lightning CSS
  `:deep` diagnostics, direct-`eval` dependency diagnostics, and bundle-size
  warnings without turning the build red.
- `git diff --check` passed for the intended final diff.
- Product file lengths were inspected. The largest touched handwritten production
  file is `GameDetails.vue` at 433 lines, below the 450-line phase limit.

No test suite, Vitest, pytest, Storybook, browser inspection, Docker command,
provider request, database migration execution, or external service request was
run.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Static contract] Made nullable focus response fields optional**

- **Found during:** Task 2 typecheck.
- **Issue:** The response model represented `focus_x` and `focus_y` as required
  keys even though old typed fixture data and clients may not contain a stored
  focus pair. Typecheck therefore failed before product behavior was evaluated.
- **Fix:** Added `None` defaults to the backend response fields, exported a local
  OpenAPI schema without starting a service, and regenerated the focused client
  type. Partial focus values remain rejected by the mutation request and handler.
- **Files modified:** `backend/endpoints/responses/rom_media.py`,
  `frontend/src/__generated__/models/RomOwnedMediaSchema.ts`.

## Deferred Post-UAT Work

- Focus save/reset and intrinsic-stage geometry tests.
- Storybook coverage for changed interactive and layout components.
- Human browser verification in the supplied UAT guide, including the required
  main-vs-branch image pairs.

## Known Stubs

None.

## Self-Check: PASSED

- Architecture documents, UAT guide, generated token CSS, response schema, and
  generated client type exist at the paths listed above.
- The documentation/UAT commit exists; the static-output and summary commit is
  recorded after this summary is committed.
