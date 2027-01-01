---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "08"
subsystem: catalog-readers
tags: [catalog, visibility, cache, handoff]
requires: [95-07, 94-VERIFICATION, 94-FOLLOWUP-CONTRACT]
provides: [bounded-reader-evidence, followup-boundaries]
affects: [catalog-correction, cache-publication]
tech-stack:
  added: []
  patterns: [synthetic-policy-probes, fail-closed-guards]
key-files:
  created: [95-READER-HANDOFF.md, WAVE-8-CHECKS.md]
  modified: [95-READER-MATRIX.md]
key-decisions:
  - Both activation guards remain closed; bounded observations do not authorize correction.
  - Preserve package order 2 through 6 before the separate correction API and UI assignments.
metrics:
  completed: 2027-01-01
---

# Phase 95 Plan 08: Reader evidence and follow-up handoff

Reconciled reader and cache observations with their actual fixtures and limits,
and discovered a music projection gap corrected in Quick `270101-opu`.

The isolated Wave 8 probe used actual metadata and ROM hash handlers and the
wrapped screenshot endpoint with synthetic SQLite, temporary bytes and
substituted screenshot dependencies. Normal and injected restricted cases
passed. Music tracks and four facets initially exposed the restricted ROM;
the Quick correction at `aa914f301` and its adapted probe passed those cases.
Earlier observations and Phase 94 retain their original scope. The handoff
records remaining identity, event-transition, cache, writer and supported
database limitations without claiming activation readiness.

## Deviations from Plan

The music gap required a separate gsd-quick correction, as directed by the job
rules. Its code, verification and architecture documentation are in
`270101-opu-SUMMARY.md`. No permanent tests were added.

## Verification

See `WAVE-8-CHECKS.md`, the Quick summary and Waves 1–7 for exact commands,
tested revisions and substitutions. The central orchestrator owns the required
Storybook wave counter. No browser, production data, NAS, release or merge.

## Self-Check: PASSED

The handoff and wave report exist; task commit `619fd4458` and Quick correction
`aa914f301` are present in the branch history.
