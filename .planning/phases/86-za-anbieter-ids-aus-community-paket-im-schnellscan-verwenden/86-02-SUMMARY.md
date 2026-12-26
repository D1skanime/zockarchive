---
phase: 86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden
plan: 02
subsystem: metadata-learning
tags: [python, metadata-scan, community-evidence, provider-validation]
requires:
  - phase: 86-01
    provides: Tokened Community exact-reference projection through LearningEvidenceMerger
provides:
  - Provider-qualified Community exact decisions below personal exact links
  - URL-free, digest-based decision audit attribution
affects: [metadata-scan, provider-fetch, scan-operation-reporting]
tech-stack:
  added: []
  patterns: [stable Community snapshot re-read, provider-qualified exact decision]
key-files:
  created: []
  modified: [backend/handler/metadata/learning/scan_decision.py]
key-decisions:
  - "Personal exact links remain authoritative before Community projections."
  - "Only supported unique Community references become provider-qualified exact targets."
  - "Audit serialization retains a context digest instead of raw source context."
patterns-established:
  - "Community provenance may nominate a validated provider fetch but never personal learning or a direct assignment."
requirements-completed: [LRN-01, LRN-02, GB-01]
duration: 14min
completed: 2026-12-26
---

# Phase 86 Plan 02: Community Scan Decision Summary

**The scan decision boundary now turns only stable, unique Community projections into provider-specific exact fetch targets, while preserving personal-link precedence and fail-open outcomes.**

## Performance

- **Duration:** 14 min
- **Started:** 2026-12-26T13:13:00Z
- **Completed:** 2026-12-26T13:27:22Z
- **Tasks:** 2 completed
- **Files modified:** 1

## Accomplishments

- Passed the original source context into both Community snapshots and retained the second token comparison before any Community target is consumed.
- Kept personal provider-qualified exact links first, then accepted only one valid Community provider and ID as an `EXACT` decision.
- Made unsupported, ambiguous, and structurally invalid Community projections attributable `OPEN` outcomes without query variants, ranked candidates, writes, or fallback identity claims.
- Added compact decision origin and stable reason-code serialization while replacing raw source context with a SHA-256 digest.

## Task Commits

1. **Task 1: Add Community exact-target ordering to the sole scan decision resolver** - `925ac282f` (feat)
2. **Task 2: Keep decision serialization safe and attributable for scan reporting** - `2c59b162c` (feat)

## Files Created/Modified

- `backend/handler/metadata/learning/scan_decision.py` - resolves Community exact references below personal exact links and serializes safe attribution.

## Decisions Made

- Community targets remain in the existing provider-qualified `exact_target_for()` contract, so another provider cannot consume them.
- A missing ordinary Community reference does not suppress the existing local ranking path, while unsupported or ambiguous Community evidence fails open explicitly.
- No repository, catalog, ROM, provider, media, or learning write path was added.

## Verification

- `cd backend && PYTHONPYCACHEPREFIX="$TMPDIR/za-86-02-pycache" uv run python -m compileall handler/metadata/learning/scan_decision.py` passed.
- `cd backend && trunk check handler/metadata/learning/scan_decision.py` passed.
- `git diff --check` passed before both task commits.
- No tests, browser, external provider, database, NAS, Docker, Portainer, or UAT resources were used.

## Deviations from Plan

None - plan executed as specified.

## Known Stubs

None.

## Next Phase Readiness

Plan 86-03 can reuse the Community-origin exact target through the existing provider-by-ID and result-validation paths, then project its later scan-operation attribution.

## Self-Check: PASSED

- `backend/handler/metadata/learning/scan_decision.py` exists.
- Task commits `925ac282f` and `2c59b162c` exist in Git history.

---
*Phase: 86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden*
*Completed: 2026-12-26*
