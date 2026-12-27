---
phase: 89-za-lernpfad-stabilisieren-und-skalieren
plan: 01
subsystem: measurement
tags: [mariadb, valkey, profiling, learning, isolation]
requires:
  - phase: 88
    provides: Offline synthetic learning evaluation that remains a separate comparator
provides:
  - Versioned isolated 100k and 500k learning service-profile contract
  - Isolated-only runner for existing scan resolver and bounded review reads
  - Root handoff for the unavailable real service baseline and after comparison
affects: [89-02, 89-03, 89-04, learning-scan]
tech-stack:
  added: []
  patterns: [Validate an explicit disposable service target before importing application configuration]
key-files:
  created:
    - backend/tools/phase89_learning_service_profile.py
    - backend/tools/phase89_learning_service_profile_fixture.json
    - docs/analysis/learning-service-profile.md
  modified: []
key-decisions:
  - "Phase 88 synthetic readings remain separate and cannot substantiate service capacity."
  - "No real profile reading is fabricated without an approved ephemeral MariaDB and cache harness."
patterns-established:
  - "Service profile tools require a marker, ephemeral target names, dedicated secret environment names, and TMPDIR-bounded output."
requirements-completed: [ZA-SCALE-B-MEASUREMENT, ZA-SCALE-B-SERVICE-PROFILE]
duration: 4min
completed: 2026-12-27
---

# Phase 89 Plan 01: Isolated learning service profile Summary

**A versioned 100k/500k service-profile contract and isolated-only resolver runner now preserve a truthful Root handoff for the missing MariaDB/cache evidence.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-27T19:45:00Z
- **Completed:** 2026-12-27T19:50:07Z
- **Tasks:** 3/3
- **Files modified:** 3

## Accomplishments

- Defined representative 100k and 500k service profiles, bounded resources, required report metrics, and a strict ephemeral target contract.
- Added a profile runner that validates its fixture and harness before importing application configuration, then invokes the unmodified scan resolver with bounded concurrent scan and review reads.
- Documented the immutable main baseline, runner revision, exact Root-only setup/run/export/cleanup handoff, and the deliberately open service proof.

## Task Commits

1. **Task 1: Define disposable service-profile inputs and evidence schema** - `f02b2bd64` (docs)
2. **Task 2: Implement a main-equivalent isolated before-profile runner** - `edcc3aae4` (feat)
3. **Task 3: Capture before evidence or produce the exact Root-only handoff** - `c3bb29ebc` (docs)

## Files Created/Modified

- `backend/tools/phase89_learning_service_profile.py` - Validates isolated-only targets and emits bounded service-path observations.
- `backend/tools/phase89_learning_service_profile_fixture.json` - Defines profile scales, workload mix, limits, required report fields, and isolation prefixes.
- `docs/analysis/learning-service-profile.md` - Documents reproducibility, measurement interpretation, and Root-only proof handoff.

## Verification

- `cd backend && uv run python -m json.tool tools/phase89_learning_service_profile_fixture.json > /dev/null` passed.
- `PYTHONPYCACHEPREFIX=<temporary directory> uv run python -m compileall backend/tools/phase89_learning_service_profile.py` passed.
- `trunk fmt` and `trunk check` passed for every changed file.
- `git diff --check` passed.
- No tests, browser checks, services, external providers, NAS scans, or persistent targets were run.

## Decisions Made

- The runner rejects inherited connection overrides, unmarked targets, non-prefixed schema/cache names, and outputs outside `TMPDIR` before application imports can establish a connection.
- SQL reports contain only normalized statement fingerprints and hashed bounded plan rows; they exclude credentials, ROM paths, fixture values, and provider URLs.
- The service proof remains open because no approved disposable MariaDB/cache harness was available in this job.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Used a temporary Python bytecode cache for static compilation**
- **Found during:** Task 2
- **Issue:** The existing `backend/tools/__pycache__` directory is owned by `nobody:nogroup` and is not writable by this checkout user, so the prescribed `compileall` command could not write its `.pyc` file.
- **Fix:** Set `PYTHONPYCACHEPREFIX` to a newly created temporary directory for the static compilation command.
- **Files modified:** None
- **Verification:** The runner compiled successfully and scoped Trunk passed.
- **Committed in:** `edcc3aae4` (task implementation)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Static validation completed without changing shared cache ownership or writing generated files into the repository.

## Issues Encountered

No approved ephemeral MariaDB/cache harness, credentials, or temporary main archive were available to the job. This is an explicit Root-only handoff condition, not an unsuccessful measurement.

## Known Stubs

None. The runner intentionally requires a real approved isolated harness rather than substituting mock service values.

## User Setup Required

Root must follow `docs/analysis/learning-service-profile.md` to provision the approved disposable harness and attach the 100k/500k main-before and branch-after reports.

## Next Phase Readiness

Plans 89-02 through 89-04 have a fixed service-evidence contract and must retain the documented open proof until Root supplies comparable isolated readings. No optimization is justified by Phase 88 values alone.

## Self-Check: PASSED

- Found all three declared artifacts.
- Found task commits `f02b2bd64`, `edcc3aae4`, and `c3bb29ebc`.

---
*Phase: 89-za-lernpfad-stabilisieren-und-skalieren*
*Completed: 2026-12-27*
