---
quick_id: 261213-o5f
job_id: 261213-26a4
status: planned
phase: 73-za-bersicht-metadaten-nach-freigegebenem-entwurf-klar-gruppi
---

# Phase 73 quality gate: decompose oversized Game Details components

## Objective

Restore the repository's 450-logical-line quality gate for the two Game Details
surfaces touched by Phase 73. Split by feature responsibility, not by arbitrary
template or style fragments, while retaining every current prop, emitted event,
route, metadata order, and rendered behavior.

## Read first

- `.planning/phases/73-za-bersicht-metadaten-nach-freigegebenem-entwurf-klar-gruppi/73-VERIFICATION.md`
- `frontend/src/v2/components/GameDetails/OverviewTab.vue`
- `frontend/src/v2/views/GameDetails.vue`
- `docs/FRONTEND_ARCHITECTURE.md` (ROM detail section)
- `.claude/skills/frontend-v2-components/SKILL.md`

## Scope and constraints

- Modify only the two named oversized runtime files and focused new modules
  under `frontend/src/v2/components/GameDetails/` or
  `frontend/src/v2/composables/` as described below.
- Keep `OverviewTab` as the public Overview panel consumed by `GameDetails`.
  Preserve its prop and `refresh` event contract, conditional ordering, all
  current metadata predicates, and the existing age-rating disclosure behavior.
- Keep `GameDetails` as the route/view owner for ROM loading, route tab state,
  Hero/background lifecycle, downloads, and selected-tab mounting. Do not move
  router, store, API, or lifecycle ownership into a presentation composite.
- New Vue presentation code is a Game Details feature composite, not a `ZA*`
  primitive. New composable code has a single named export, explicit types, and
  no module-load side effects, per the v2 component constitution.
- Do not change locales, generated types, API/service/store contracts, tests,
  browser automation, services, production build, or Trunk. Do not add or run
  tests. Run only the frontend typecheck and Git diff checks named below.
- The current ROM-detail architecture paragraph already documents the stable
  external ownership boundary. No documentation edit is expected because this
  is an internal responsibility extraction; revise only the precise paragraph
  if the resulting ownership would make it false.

## Tasks

### Task 1: Extract the Overview metadata-groups feature composite

**Files:**

- Modify: `frontend/src/v2/components/GameDetails/OverviewTab.vue`
- Create: `frontend/src/v2/components/GameDetails/OverviewMetadataGroups.vue`

**Action:** Move the coherent four-group metadata presentation from
`OverviewTab` into `OverviewMetadataGroups.vue`: Spielinformationen including
the collection-tile projection, Genre und Themen, Entwicklung und Spielwelt,
and the conditional Altersfreigaben group. The new feature composite owns only
the data and presentation needed for those groups: the collection-store lookup,
WebP collection-cover projection, fact predicates, PC release-date formatting,
InfoGrid grouping, PlayerCountBadge, CollectionTile, and the existing
AgeRatingBadges invocation. Define a typed prop interface for the values that
remain route-derived (`rom`, `sections`, revision/last-played/player-count,
game modes, and user collections). Preserve current headings, group predicates,
field ordering, smart-collection routes/kinds, locale-aware release-date
formatting, and AgeRatingBadges as the sole rating resolver/disclosure owner.

Leave `OverviewTab` responsible for description editing, overview artwork and
video surfaces, HLTB, related-game sections, attribution, and the `refresh`
emit. It passes unchanged route-derived values to the feature composite rather
than reimplementing derived collection or metadata logic. Remove moved imports,
computed values, template blocks, and styles from the parent so
`OverviewTab.vue` is below 450 logical lines. Do not add an index-only barrel
or an artificial CSS-only split.

**Done:** `OverviewTab.vue` remains the compatible Overview entry surface below
450 logical lines, and `OverviewMetadataGroups.vue` owns one coherent,
feature-specific metadata composition without visible or behavioral drift.

### Task 2: Extract route-derived Overview data from the Game Details view

**Files:**

- Modify: `frontend/src/v2/views/GameDetails.vue`
- Create: `frontend/src/v2/composables/useGameDetailsOverviewData.ts`

**Action:** Create `useGameDetailsOverviewData` as the sole focused owner of
Overview-only derivations currently embedded in `GameDetails`: resolver-backed
description selection, genre/theme/company/franchise/collection InfoGrid
section construction, normalized player count, user collections, last-played
value, selected overview screenshots, and related-game source arrays used by
`OverviewTab`. Accept the required reactive ROM, locale/translator, and PC
platform predicate inputs explicitly; return the existing values with their
current names and TypeScript-compatible shapes so the view's existing
`<OverviewTab>` call site remains behaviorally equivalent. Keep the existing
role-item mapping semantics, manual-description provider selection, IGDB
identity guard, placement filtering/sorting, and owned-media content URLs
exactly as they are.

`GameDetails.vue` retains title, Hero/cover/background state, route and tab
lifecycle, verification, achievements, download state, and tab assembly. Wire
it to the composable instead of duplicating any computation, remove the moved
imports and declarations, and keep both the view and new composable below 450
logical lines. Re-read the ROM-detail architecture paragraph: retain it without
an edit when it still accurately describes the external view and OverviewTab
responsibilities; only correct an inaccurate ownership sentence if extraction
changes that documented contract.

**Done:** `GameDetails.vue` is below 450 logical lines and still presents the
same Overview data through the same tab selection, while one focused,
side-effect-free composable owns all Overview-only metadata derivation.

### Task 3: Perform the permitted static gate and record the narrow scope

**Files:**

- Modify: `frontend/src/v2/components/GameDetails/OverviewTab.vue`
- Create: `frontend/src/v2/components/GameDetails/OverviewMetadataGroups.vue`
- Modify: `frontend/src/v2/views/GameDetails.vue`
- Create: `frontend/src/v2/composables/useGameDetailsOverviewData.ts`
- Modify only if accuracy requires it: `docs/FRONTEND_ARCHITECTURE.md`

**Action:** Inspect the final diff for responsibility leakage and contract
drift. Confirm the two former oversized runtime files are each under 450
logical lines through the named coherent extraction boundaries, that the
feature composite has no router/API/store responsibility beyond its existing
collection display lookup, and that the composable has no lifecycle side
effects. Confirm no unrelated file, locale, generated contract, test, service,
or architecture wording changed. Record in the implementation handoff why no
architecture edit was necessary, unless Task 2 made one required.

**Verify:**

```bash
cd frontend && npm run typecheck
git diff --check
git diff -- frontend/src/v2/components/GameDetails/OverviewTab.vue frontend/src/v2/components/GameDetails/OverviewMetadataGroups.vue frontend/src/v2/views/GameDetails.vue frontend/src/v2/composables/useGameDetailsOverviewData.ts docs/FRONTEND_ARCHITECTURE.md
```

**Done:** The permitted typecheck and whitespace/diff evidence pass, the diff
contains only this responsibility-preserving decomposition (plus a necessary
architecture accuracy correction, if any), and no tests, browser, service, or
broader build command has run.

## Acceptance criteria

- `OverviewTab.vue` and `GameDetails.vue` are each below 450 logical lines.
- `OverviewMetadataGroups.vue` owns exactly the four conditional Overview
  metadata groups and their collection display preparation, with the existing
  rendered order and predicates unchanged.
- `useGameDetailsOverviewData.ts` owns the route-derived Overview data without
  changing manual-description, media-placement, InfoGrid, or related-game
  contracts.
- The Game Details route remains the owner of data loading, navigation, Hero,
  backgrounds, downloads, and tab lifecycle.
- Documentation remains unchanged when its existing external responsibility
  description is still accurate; if changed, it describes the final current
  ownership rather than Phase history.
- No tests, browser automation, service/runtime operation, Trunk, or production
  build is added or run.

## Verification

Run only:

```bash
cd frontend && npm run typecheck
git diff --check
git diff -- frontend/src/v2/components/GameDetails/OverviewTab.vue frontend/src/v2/components/GameDetails/OverviewMetadataGroups.vue frontend/src/v2/views/GameDetails.vue frontend/src/v2/composables/useGameDetailsOverviewData.ts docs/FRONTEND_ARCHITECTURE.md
```

Expected: TypeScript accepts the preserved component/composable contracts,
whitespace validation passes, and the diff is restricted to the two coherent
extractions plus documentation only when accuracy requires it.
