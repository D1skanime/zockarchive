---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
plan: 02
subsystem: metadata-learning
tags: [learning, community-evidence, scan, providers]
requires:
  - plan: 85-01
    provides: provider-qualified personal learning projections
  - plan: 85-05
    provides: versioned active community-evidence snapshots
provides:
  - bounded provider-specific learned lookup variants
  - read-only personal-over-community evidence merger
  - versioned fail-open cache invalidation for scan learning
affects: [85-04, 85-06]
verification:
  - focused compileall for changed scan and learning modules
  - focused trunk check for changed modules and architecture documentation
  - git diff --check
---

# Phase 85 Plan 02 Summary

Implemented conservative learned query transfer for the existing metadata scan
pipeline without changing confirmation data, provider adapters, or scan types.

## Delivered

- Added a read-only evidence merger. Active personal evidence is preferred over
  catalog suggestions for the same provider. Community observations are grouped
  by their stable package evidence key, never package row, local ROM ID, or
  repeated import.
- Added a versioned bounded transformation grammar: original provider-safe
  title, deterministic Unicode transliteration when different, and at most one
  independently supported learned title per provider. Durable sequel, edition,
  serial, region, language and source-context gates keep uncertain cases open.
- Cache keys include platform, source digest, provider, bounded variant index,
  personal derived-state version, and community generation/projection tokens.
  A concurrent personal or community lifecycle change fails open. The global
  catalog projection version also invalidates after a failed-generation state
  transition.
- Routed finite variants through the existing IGDB, MobyGames, ScreenScraper
  and LaunchBox `UNMATCHED` fallback paths only. Hash and exact provider-ID
  lookups remain earlier and authoritative; QUICK behavior is unchanged.
- Kept the local ranker as a deterministic ordering model. The code and
  architecture document record why a LogisticRegression dependency and an
  uncalibrated probability claim are both inappropriate here.
- Documented precedence, cache/lifecycle invalidation, lookup-only semantics,
  bounds, and deferred unseen-title/multi-platform UAT measurement.

## Verification

- Focused `trunk check` passed for all seven changed backend modules and
  `docs/BACKEND_ARCHITECTURE.md`.
- Focused `compileall` passed with bytecode routed to a temporary cache.
- `git diff --check` passed.
- No tests were written or run. No provider, browser, Docker, database, NAS,
  deployment, or live runtime action was performed.

## Follow-up boundary

Live UAT must measure transfer on held-out names and platforms, provider request
counts, false platform/edition matches, and lifecycle rollback/retraction. This
implementation deliberately makes no quality or calibrated-probability claim.
