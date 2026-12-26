---
phase: 86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden
plan: 01
subsystem: metadata-catalog
tags: [python, sqlalchemy, community-evidence, metadata-scan]
requires:
  - phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
    provides: Active catalog generations, lifecycle filtering, and portable Community evidence
provides:
  - Fail-closed, provider-qualified Community exact-reference projection
  - Read-only merger fields and cache tokens for later scan decisions
affects: [metadata-learning, scan-decision, provider-fetch]
tech-stack:
  added: []
  patterns: [generation-tokened read projection, canonical protected-context matching]
key-files:
  created: []
  modified:
    - backend/handler/metadata_catalog/community_evidence_projection.py
    - backend/handler/metadata/learning/evidence_merge.py
key-decisions:
  - "Schema-2 evidence already contains the required identity facts, so no package change or migration was added."
  - "Unsupported or ambiguous Community context remains an attributable open outcome."
patterns-established:
  - "Community evidence can nominate a provider-qualified target only through the generation-tokened read boundary."
requirements-completed: [LRN-01, CAT-01]
duration: 12min
completed: 2026-12-26
---

# Phase 86 Plan 01: Community Exact-Reference Boundary Summary

**Tokened Community provenance can now nominate one uniquely corroborated provider-qualified fetch target without creating a personal confirmation or ROM assignment.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-26T13:10:00Z
- **Completed:** 2026-12-26T13:22:15Z
- **Tasks:** 3
- **Files modified:** 2

## Accomplishments

- Added a frozen exact-reference projection that accepts only active, valid, non-retracted evidence whose complete canonical context and provider identity corroborate one target.
- Kept protected context signals, including region, language, edition, serial, and sequel, in fixed-order exact matching and exposed only a digest for attribution.
- Extended the read-only evidence merger with Community origin, stable reason codes, and exact-reference lifecycle tokens.

## Task Commits

Each task was committed atomically:

1. **Task 1: Derive fail-closed Community exact references from the active generation** - `e40e0ef97` (feat)
2. **Task 2: Document the projection-boundary invariant in code** - `7d5a7dcec` (docs)
3. **Task 3: Merge Community exact references below personal authority** - `b36583698` (feat)

## Files Created/Modified

- `backend/handler/metadata_catalog/community_evidence_projection.py` - Read-only exact-reference values, protected-context matching, lifecycle filtering, and URL-free attribution.
- `backend/handler/metadata/learning/evidence_merge.py` - Exposes Community exact-reference state and invalidation tokens without promoting it to local learning.

## Decisions Made

- The existing schema-2 package fields are sufficient for exact identity proof, so package DTOs, migrations, and persistent models remain unchanged.
- Any unsupported provider, invalid lifecycle record, missing context, or multiple target fails open with a bounded reason code.
- Community values retain lower authority than personal evidence. This plan exposes the projection only; the next plan applies precedence in the sole scan decision resolver.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## Verification

- `PYTHONPYCACHEPREFIX="$TMPDIR/za-86-01-pycache" uv run python -m compileall handler/metadata_catalog/community_evidence_projection.py handler/metadata/learning/evidence_merge.py` passed.
- `trunk check handler/metadata_catalog/community_evidence_projection.py handler/metadata/learning/evidence_merge.py` passed.
- No tests, browser, database, Docker, Portainer, NAS, or external provider requests were run.

## Next Phase Readiness

Plan 86-02 can consume `community_exact_reference`, its bounded reason, and lifecycle cache tokens only through `LearningEvidenceMerger` to preserve personal and hash authority in the existing scan-decision boundary.

## Self-Check: PASSED

- The two modified production files and this summary exist.
- Task commits `e40e0ef97`, `7d5a7dcec`, and `b36583698` exist on the assigned branch.

---

*Phase: 86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden*
*Completed: 2026-12-26*
