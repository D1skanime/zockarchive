---
quick_id: 261213-ppi
job_id: 261213-26a4
phase: 73-za-bersicht-metadaten-nach-freigegebenem-entwurf-klar-gruppi
status: complete
completed: 2026-12-13
commit: a4f299039
---

# Live-UAT: desktop grid for the three Overview metadata groups

The three conditionally present primary Overview metadata groups now share the
approved desktop grid, while the existing age-rating group remains a following
full-width sibling.

## Delivered

- `OverviewMetadataGroups.vue` wraps only Spielinformationen, Genre & Themen,
  and Entwicklung & Spielwelt in a `1fr 1fr 1.15fr` grid.
- Every primary group remains independently conditional and has `min-width: 0`
  so long label values and existing chips can wrap inside its column.
- `detail-stacked` and `xs` explicitly collapse the primary grid to one column.
- The full existing `AgeRatingBadges` call, its accessible extra-rating
  disclosure, and both `InfoGrid` group assignments remain unchanged.

## Verification

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing Vite warnings about legacy
  `:deep` syntax, a dependency `eval`, and large chunks remained warnings only.
- `trunk check frontend/src/v2/components/GameDetails/OverviewMetadataGroups.vue docs/FRONTEND_ARCHITECTURE.md` passed after applying the component's required formatting.
- `git diff --check` passed.
- Scope inspection confirmed that only
  `OverviewMetadataGroups.vue` changed. `docs/FRONTEND_ARCHITECTURE.md`
  already correctly describes the component's stable ownership and was left
  unchanged.

## Constraints retained

No test suite, browser automation, container, external request, runtime-data
change, deployment, merge, push, or release action occurred. Root Live-UAT
remains responsible for the requested desktop, tablet, and mobile inspection.

## Self-Check: PASSED

- `a4f299039` exists and contains the product correction.
- This summary records the completed quick task and its permitted static gates.
