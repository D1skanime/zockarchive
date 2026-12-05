---
quick_id: 261205-phase59-uat-line-limit
title: Keep the Phase 59 UAT correction within frontend decomposition limits
status: complete
completed: 2026-12-05
---

# Phase 59 UAT line-limit correction

## Finding and correction

The normal `ki-run gate za --mode quick --base main` could not create its
manual evidence directory because that ki-run data path is read-only in this
agent environment. The identical Quick-Gate implementation was run with an
isolated temporary output directory instead. Its first completed pass found
only two new line-limit violations: `RefreshMetadataDialog.vue` had grown from
877 to 897 lines and `ZACarousel.vue` from 734 to 746 lines.

- `useSingleRomMediaRefresh` now owns the existing one-ROM durable media scan,
  terminal observation, canonical detail reload, and outcome projection. The
  dialog keeps form state, request construction, and opening/closing.
- `useCarouselNavigation` now owns the generic carousel index, direction,
  keyboard, and emitted navigation behavior. `ZACarousel` remains the sole
  title-aware Artwork/Logo viewer and keeps its public props, thumbnail strip,
  Teleport, and rendering behavior.

The affected SFCs are now smaller than their main-branch versions:

| File | main | corrected branch |
| --- | ---: | ---: |
| `RefreshMetadataDialog.vue` | 877 | 874 |
| `ZACarousel.vue` | 734 | 679 |

## Verification

- `cd frontend && npm run typecheck`: passed.
- Scoped `trunk fmt` and `trunk check --no-fix` for the two SFCs and two new
  helpers: passed.
- `git diff --check`: passed.
- The first temporary Quick Gate passed hygiene, naming, host contracts,
  TypeScript, Trunk, secret, protected-path, test-integrity, project-separation,
  main-integrity, and GSD-contract checks; it identified only the line-limit
  finding corrected here.

After the scoped commit, the same temporary-output Quick Gate completed green:
repository hygiene, naming, host contracts, frontend typecheck, Trunk, secret
scan, protected paths, line limits, test-integrity, project separation,
main-integrity, and the Phase 59 GSD contract all passed. The frontend-unit and
pytest-MariaDB steps were correctly skipped before human UAT.

No tests, test suites, browser actions, provider probes, production/NAS access,
or service changes were performed. The UAT remains Root-run browser work and is
not claimed by this summary.
