---
phase: 89-za-lernpfad-stabilisieren-und-skalieren
plan: 04
subsystem: learning-lifecycle
tags: [python, sqlalchemy, learning, lifecycle, versioning, fail-open]
requires:
  - phase: 89-01
    provides: Isolated service-profile contract and Root-only evidence handoff
  - phase: 89-02
    provides: Token-validated bounded resolver caches and OPEN semantics
  - phase: 89-03
    provides: Profile-gated no-change decision for lifecycle query changes
provides:
  - Explicit transactional authority and derived-state-version invariant
  - Documented synchronous lifecycle decision pending isolated evidence
  - Root-only lifecycle failure and recovery measurement contract
affects: [89-05, learning-scan, metadata-learning, isolated-service-profile]
tech-stack:
  added: []
  patterns: [Transactional authority before derived-state version advancement, profile-gated durable dispatch]
key-files:
  created:
    - docs/analysis/learning-lifecycle-isolation.md
  modified:
    - backend/handler/metadata/learning/evidence_lifecycle.py
    - backend/handler/metadata/learning/repository.py
key-decisions:
  - "Retain the existing synchronous lifecycle transaction because no approved isolated service evidence demonstrates a safe durable-job alternative."
  - "Treat stale, missing, contradictory, failed, duplicate, restarted, and backlogged derived state as OPEN, preserving conventional provider detection."
patterns-established:
  - "Advance derived-state version only after all derived projections have been replaced in the authority transaction."
  - "Do not connect a lifecycle rebuild to durable dispatch without a revision-bound idempotency and recovery proof."
requirements-completed: [ZA-SCALE-B-LIFECYCLE, ZA-SCALE-B-FALLBACK]
duration: 6min
completed: 2026-12-27
---

# Phase 89 Plan 04: Learning lifecycle isolation Summary

**The learning lifecycle now explicitly keeps authority mutations and complete derived projections transactional, with token-checked OPEN fallback while isolated rebuild and recovery evidence remains Root-owned.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-12-27T19:57:00Z
- **Completed:** 2026-12-27T20:03:08Z
- **Tasks:** 3/3
- **Files modified:** 3

## Accomplishments

- Retained the existing synchronous rebuild because the required isolated 100k/500k MariaDB/cache measurements are unavailable, avoiding an unproven queue dependency.
- Made the transaction and version-advance invariant explicit at the lifecycle and repository boundary.
- Added a lifecycle record that distinguishes source inspection from pending service proof and specifies the Root-only recovery evidence.

## Task Commits

1. **Task 1: Measure lifecycle authority and interactive-path cost** - `b0cd1201c` (docs)
2. **Task 2: Preserve immediate authority and isolate rebuild work only when proven safe** - `c4681ba75` (docs)
3. **Task 3: Document isolated failure and recovery evidence** - `d96b34561` (docs)

## Files Created/Modified

- `docs/analysis/learning-lifecycle-isolation.md` - States the no-change decision, coherent token contract, OPEN fallback, and exact Root evidence handoff.
- `backend/handler/metadata/learning/evidence_lifecycle.py` - Documents the atomic projection replacement and version transition invariant.
- `backend/handler/metadata/learning/repository.py` - Documents the transactional authority boundary and evidence gate for any durable dispatcher.

## Verification

- `PYTHONPYCACHEPREFIX=<temporary directory> uv run python -m compileall handler/metadata/learning/repository.py handler/metadata/learning/evidence_lifecycle.py tasks/scan_operation_dispatch.py` passed.
- Scoped `trunk fmt` and `trunk check` passed for the changed Python and documentation files.
- `git diff --check` passed after each task.
- No tests, browser automation, external providers, NAS access, services, Docker, queue operation, deployment, or persistent data mutation ran.

## Decisions Made

- Retained synchronous rebuild rather than reusing the existing scan-operation dispatcher, because the planned isolated evidence has not shown an interactive-path budget breach or a safe revision-bound recovery implementation.
- Kept failed, changing, missing, stale, contradictory, duplicate, restarted, and backlogged derived state ineligible for learned output. The resolver returns attributable OPEN results and conventional detection remains available.

## Deviations from Plan

None - plan executed exactly as written. The plan's conditional durable-rebuild work resolved to retaining the existing transaction because its required isolated evidence is absent.

## Issues Encountered

No approved disposable MariaDB/cache harness, service image, credentials, or temporary main archive was available. This is the planned Root-only evidence handoff, not a passed service measurement.

## Known Stubs

None. The document intentionally records unavailable lifecycle evidence as open rather than inserting placeholder metrics or an unproved queue implementation.

## User Setup Required

Root must use `docs/analysis/learning-service-profile.md` and `docs/analysis/learning-lifecycle-isolation.md` to run comparable main-before and final branch-after isolated 100k/500k reports, including authority transitions, worker/restart/backlog behavior, and recovery evidence.

## Next Phase Readiness

Plan 89-05 can rely on explicit transactional lifecycle and OPEN fallback behavior, but must retain the open service proof. No durable lifecycle job, queue dependency, or performance claim is ready without the documented isolated evidence.

## Self-Check: PASSED

- Found `docs/analysis/learning-lifecycle-isolation.md`, `backend/handler/metadata/learning/evidence_lifecycle.py`, and `backend/handler/metadata/learning/repository.py`.
- Found task commits `b0cd1201c`, `c4681ba75`, and `d96b34561`.

---
*Phase: 89-za-lernpfad-stabilisieren-und-skalieren*
*Completed: 2026-12-27*
