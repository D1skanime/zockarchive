---
phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner
plan: 08
status: awaiting-human-dev-uat
subsystem: testing-and-documentation
tags: [scanner, owned-media, logo, uat, trunk, openapi]
requires:
  - phase: 59-02
    provides: Mapping-aware scanner platform projection
  - phase: 59-03
    provides: Scanner projection cache invalidation and refresh
  - phase: 59-04
    provides: Owned logo candidates and atomic active-logo contract
  - phase: 59-05
    provides: Role-correct IGDB artwork reconciliation
  - phase: 59-06
    provides: Provider-qualified artwork and logo inventory reconciliation
  - phase: 59-07
    provides: Detail-header active-logo controls and rendering
provides:
  - Canonical scanner mock-seam repair with its existing domain assertions retained
  - Architecture documentation for active-logo ownership, provenance, and header-only fallback
  - Concrete changed-behavior and visual-only Dev-UAT steps with an honest pre-UAT evidence ledger
affects: [human-dev-uat, post-uat-deterministic-coverage, scanner, provider-media, logo-media]
tech-stack:
  added: []
  patterns: [canonical extracted test seam, policy-bounded verification ledger]
key-files:
  created:
    - .planning/phases/59-za-artwork-bernahme-und-veraltete-plattform-im-scanner/59-UAT.md
  modified:
    - backend/tests/endpoints/sockets/test_scan.py
    - docs/BACKEND_ARCHITECTURE.md
    - docs/FRONTEND_ARCHITECTURE.md
key-decisions:
  - "Keep the four scanner assertions unchanged and patch only handler.scan_mapping_inventory.current_checkpoint_command."
  - "Record unavailable local OpenAPI generation and the pre-existing migration downgrade failure as blocked evidence, without starting services or changing unrelated migrations."
  - "Keep human Dev-UAT split between changed behavior and visual-only review, with no browser or provider-live claim before approval."
patterns-established:
  - "Provider-owned logo candidates remain role-correct media, not gallery or background placements."
requirements-completed: []
duration: resumed
completed: 2026-12-04
---

# Phase 59 Plan 08: UAT-Ready Scanner and Media Contract Summary

**The canonical scanner mock repair, active-logo architecture contract, and a concrete non-production Dev-UAT ledger are ready, while human Dev-UAT remains the blocking task.**

## Performance

- **Duration:** Resumed execution
- **Completed tasks:** 2 of 3
- **Files modified:** 5

## Accomplishments

- Repaired the four approved scanner mock paths at the extracted canonical seam
  without changing product behavior or domain assertions.
- Documented atomic active-logo selection, authorized content exposure,
  provenance, and textual header fallback in backend and frontend architecture.
- Prepared reproducible desktop/mobile Dev-UAT steps and separated behavior
  checks from visual-only review.

## Task Commits

1. **Task 1: Repair exactly four existing scanner mocks at the canonical seam** - `10dfc1316` (test)
2. **Task 2: Complete the bounded pre-UAT verification sequence and finalise documentation** - pending this documentation commit (docs)

## Verification Evidence

- The approved isolated scanner rerun previously passed: **6 passed, 110
  deselected**. It remains the only pytest evidence used before UAT.
- `npm run typecheck`, both locale validators, and `npm run build` passed.
- Scoped `trunk fmt --no-fix` passed; scoped `trunk check --no-fix` reported no
  new issues and one existing issue.
- `npm run generate` is blocked because no configured local OpenAPI endpoint is
  available. No backend was started.
- The isolated migration check is blocked by the existing MariaDB downgrade in
  migration 0144, where a foreign-key requirement prevents dropping
  `ix_rom_version_transition_lookup`.
- The regular ki-run regression was not invoked because its quick mode is not
  proven to avoid the policy-prohibited complete suite.

## Deviations from Plan

None. The local OpenAPI and migration outcomes are recorded as planned
policy-limited evidence, not passed checks.

## Known Stubs

None. The UAT guide deliberately contains unfilled human-observation fields;
they are the pending checkpoint, not product stubs.

## Next Phase Readiness

Task 3 is the blocking human Dev-UAT checkpoint. Use only a configured
non-production fixture and record the fixture, action, response class,
provenance, and selected-media before/after state in `59-UAT.md`. Post-UAT
deterministic coverage remains deferred until explicit approval.

## Self-Check: PASSED

The committed documentation artifacts and both task commits exist. The plan is
intentionally not complete until the human Dev-UAT checkpoint has been resolved.
