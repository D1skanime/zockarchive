---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "02"
subsystem: catalog-cache
tags: [visibility, cache, isolation]
requires: [95-01]
provides: [cache-version-evidence, precommit-invalidation-risk]
affects: [package-2, package-6]
tech-stack:
  added: []
  patterns: [versioned-cache, restricted-policy-bypass]
key-files:
  modified: [docs/BACKEND_ARCHITECTURE.md]
  created: [WAVE-2-CHECKS.md]
key-decisions:
  - Keep both guards closed; post-commit cache publication remains unproven.
---

# Phase 95 Plan 02: catalog cache boundary summary

An isolated two-ROM SQLite/FakeRedis probe exercised the real query builder and three cache paths, found restricted-policy bypass working in that setup, and reproduced stale cache publication when invalidation precedes a concurrent commit. Architecture documents the resulting boundary. No runtime changes were made.

## Task commits

- `55dea3770`: cache contract documentation. Runtime was unchanged; the existing version watch and policy bypass were retained.

## Deviations and limitations

The first minimal synthetic schema substitutes facet extraction and narrows count to an ID projection. A second generated-column SQLite schema exercises actual public and physical list/detail readers, search and real facet collection; it omits production constraints and uses a SQLite-compatible search branch. Actual endpoint transaction interleavings and supported engines remain open, as detailed in WAVE-2-CHECKS.md. The observed pre-commit invalidation counterexample is reserved for the explicitly excluded writer/integration packages; neither guard is opened. No global cache or writer safety is claimed.

## Self-Check: PASSED

The architecture document and wave report exist, and commit `55dea3770` exists. This self-check does not assert that the open acceptance cases passed.
