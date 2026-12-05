---
quick_id: 261205-phase59-uat-line-limit
title: Keep the Phase 59 UAT correction within frontend decomposition limits
status: planned
created: 2026-12-05
scope: phase59-uat-quality-gate-line-limits
depends_on:
  - 261204-phase59-uat-refresh-and-media-ui
---

# Decompose the touched Phase 59 UAT frontend boundaries

## Confirmed finding

The final static Quick Gate passed hygiene, naming, host contracts, TypeScript,
Trunk, secrets, protected paths, test-integrity, project separation, main
integrity, and the bound Phase 59 GSD contract. It correctly rejected the
branch because the Phase 59 UAT correction increased two legacy Vue files that
are already beyond the 450-line limit:

- `RefreshMetadataDialog.vue` grew from 877 to 897 lines.
- `ZACarousel.vue` grew from 734 to 746 lines.

This is a structural quality finding, not a reason to weaken the line rule or
change user-visible behavior. No tests, browser automation, provider request,
or full suite is allowed before the pending human UAT.

## Execution plan

### Task 1: Extract the single-ROM media-operation lifecycle

**Files:**

- `frontend/src/v2/components/Dialogs/RefreshMetadataDialog.vue`
- `frontend/src/v2/composables/useSingleRomMediaRefresh.ts`

**Action:** Move only the durable single-ROM media-operation start, terminal
settlement, canonical ROM reload, and localized result projection into a
typed composable. The dialog remains responsible for its provider-selection
form and for opening/closing UI. The composable owns the operation disposal
and exposes the existing `refreshingMedia` state and `refresh()` action.
Keep the same `buildLibraryScanRequest`, `useLibraryOperation`, snackbar,
canonical store refresh, selected providers, operation status outcomes, and
optimistic-concurrency behavior. Do not add a second media pipeline or change
API calls.

**Done:** The dialog is below its main-branch size and delegates one cohesive
operation lifecycle to a reusable, typed v2 composable.

### Task 2: Extract generic carousel navigation state

**Files:**

- `frontend/src/v2/lib/overlays/ZACarousel/ZACarousel.vue`
- `frontend/src/v2/lib/overlays/ZACarousel/useCarouselNavigation.ts`

**Action:** Move the generic index clamping, directional navigation and
keyboard handling into a local primitive helper. Retain the public
`ZACarousel` props/events, title prop, Teleport, one shared viewer, thumbnail
scrolling, and all existing markup/style behavior. The helper remains generic
and has no product, i18n, store, or media knowledge.

**Done:** `ZACarousel.vue` is below its main-branch size while its title-aware
shared Artwork/Logo viewer contract stays unchanged.

### Task 3: Verify, document, and commit the scoped repair

**Files:**

- `.planning/quick/261205-phase59-uat-line-limit/PLAN.md`
- `.planning/quick/261205-phase59-uat-line-limit/SUMMARY.md`

**Action:** Run only allowed static checks: frontend typecheck, file-scoped
Trunk, line-count/line-limit inspection, and `git diff --check`. Record the
actual output, including that the normal `ki-run gate` could not create its
manual evidence directory under the constrained environment and that the same
Quick-Gate implementation was then run with a temporary output directory.
Do not claim browser or provider evidence. Commit only the decomposition and
its Quick artifacts; leave pre-existing ROADMAP/STATE edits untouched.

**Done:** The final allowed static gate is green, no tests are run or changed,
and Phase 59 is ready for the Root-run Dev UAT.
