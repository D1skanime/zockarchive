---
phase: 80-za-stabile-verbindungsueberwachung-und-langsame-antworten-un
plan: "01"
subsystem: frontend connection monitoring
tags: [vue, pinia, axios, heartbeat, availability]
requires:
  - phase: 80-za-stabile-verbindungsueberwachung-und-langsame-antworten-un
    provides: Existing Axios interceptor, heartbeat store, and v2 status banner
provides:
  - Evidence-only Axios reachability events
  - Generation-guarded single-flight heartbeat coordinator
  - Recovery that preserves the current SPA document
affects: [frontend architecture, live UAT, connection monitoring]
tech-stack:
  added: []
  patterns: [evidence versus authoritative heartbeat confirmation, bounded retry hysteresis]
key-files:
  created: []
  modified:
    - frontend/src/services/api/index.ts
    - frontend/src/stores/heartbeat.ts
    - frontend/src/v2/composables/useServerConnection/index.ts
key-decisions:
  - "Endpoint failures emit suspect evidence and require a coordinated heartbeat confirmation."
  - "Two current heartbeat failures are required before the shared connection state becomes offline."
  - "Connection recovery never reloads the SPA."
patterns-established:
  - "Only the app-lifetime connection coordinator commits coordinated heartbeat results."
requirements-completed: [D-01, D-02, D-04]
duration: 4min
completed: 2026-12-20
---

# Phase 80 Plan 01: Connection Evidence and Heartbeat Coordination Summary

**Axios endpoint outcomes now remain evidence until a single, generation-guarded heartbeat coordinator confirms a sustained outage, and recovery preserves SPA state.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-20T19:51:14Z
- **Completed:** 2026-12-20T19:55:26Z
- **Tasks:** 2/2
- **Files modified:** 3

## Accomplishments

- Changed response-less and non-heartbeat 5xx requests from offline verdicts to suspect evidence while retaining cancellation, 401, 403, and 4xx behavior.
- Returned guarded heartbeat probe outcomes so the coordinator can commit only its current generation.
- Added one app-lifetime timer and single-flight heartbeat path with bounded retry hysteresis, without reconnect reloads.

## Task Commits

1. **Task 1: Make interceptor outcomes evidence, not an outage verdict** - `8f19ac040` (fix)
2. **Task 2: Coordinate heartbeat confirmation and recovery without reload** - `de65d3947` (feat)

## Files Created/Modified

- `frontend/src/services/api/index.ts` - Emits reachability evidence and excludes heartbeat failures from recursive evidence.
- `frontend/src/stores/heartbeat.ts` - Returns a typed probe result and permits coordinator-controlled state commits.
- `frontend/src/v2/composables/useServerConnection/index.ts` - Owns passive evidence, polling, manual retry, generations, and recovery scheduling.

## Decisions Made

- A single failed endpoint never directly sets the global offline state.
- A successful newer request supersedes older suspect evidence, while late probe results cannot overwrite the newer generation.
- Two consecutive current heartbeat failures provide bounded hysteresis before offline state is committed.

## Static Verification

- `npm run typecheck` passed.
- Focused `trunk check` passed for the changed frontend files.
- `npm run build` passed. Existing warnings concern unrelated `:deep` CSS syntax and `vue3-pdf-app` direct `eval`.
- No tests, browser automation, browser harness, deployment, Docker, NAS, provider, or production actions ran.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Prevented heartbeat confirmation failures from recursively becoming suspect evidence**
- **Found during:** Task 2
- **Issue:** A response-less `/heartbeat` failure would still dispatch `backend-suspect`, creating recursive confirmation attempts.
- **Fix:** Excluded heartbeat URLs from the response-less evidence branch.
- **Files modified:** `frontend/src/services/api/index.ts`
- **Verification:** Typecheck, focused Trunk check, and production build passed.
- **Committed in:** `de65d3947`

**Total deviations:** 1 auto-fixed (Rule 1)

## Known Stubs

None.

## Issues Encountered

The plan's `trunk check --filter <path>` notation targets linters rather than paths in the installed Trunk CLI. The equivalent focused path invocation passed.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

The connection contract is ready for Root's desktop and mobile Live UAT. Post-UAT regression tests remain deliberately deferred.

## Self-Check: PASSED

- Required source files and both task commits exist.

---
*Phase: 80-za-stabile-verbindungsueberwachung-und-langsame-antworten-un*
*Completed: 2026-12-20*
