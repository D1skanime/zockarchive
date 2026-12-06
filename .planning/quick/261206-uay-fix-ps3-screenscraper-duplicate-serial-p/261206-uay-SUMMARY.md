---
status: complete
quick_id: 261206-uay
job_id: 261206-b825
subsystem: metadata-provider
tags: [ps3, screenscraper, serial-lookup, static-validation]
requires:
  - Phase 61 PS3 ScreenScraper serial matching
provides:
  - conflict-marked PS3 evidence cannot trigger an exact ScreenScraper serial request
affects: [post-uat-ps3-screenscraper-regression-tests]
key-files:
  modified: [backend/handler/metadata/ss_handler.py]
key-decisions:
  - "Conflicting PS3 Title-ID evidence overrides explicit caller input for exact provider requests."
verification: trunk-scoped-check-and-source-assertion
completed: 2026-12-06
---

# PS3 ScreenScraper duplicate serial probe correction summary

**Conflict-marked PS3 Title-ID evidence now suppresses every exact ScreenScraper serial lookup while retaining the established hash and name fallback paths.**

## Correction and review response

The review finding was correct: the previous selection gave an explicit
`ps3_title_id` priority over `ps3_title_id_conflict`, so conflict-marked
evidence could issue a duplicate exact `serial_number` request after the
dedicated exact probe had missed. The selection now evaluates the conflict
first and assigns no serial number in that state, including when a caller
supplies a Title-ID. The subsequent PS3 `ps3_serial_only` behavior, hash
lookup, name search, and non-conflicting serial-title normalization are
unchanged.

Architecture documentation needs no update. This is a local provider-call
invariant documented beside the guard; it changes no public data flow,
interface, schema, provider configuration, or scan orchestration contract.

## Verification

- `trunk check backend/handler/metadata/ss_handler.py` passed with `Checked 1 file` and `No issues`.
- The focused `rg` source assertion passed. It confirms that the PS3 exact-call
  path assigns `None` when `ps3_title_id_conflict` is true.
- `git diff --check` passed before the code commit.
- No test suite, browser, ScreenScraper/provider request, development service,
  database, container, or production resource was used.

## Mandatory post-UAT follow-up

After accepted live UAT, add and run one service-level regression contract in
the existing PS3 ScreenScraper test area. Mock and count
`handler.ss_service.get_game_info` to prove that one exact PS3 serial miss
performs one exact call and still reaches the established hash miss and name
fallback; an exact hit returns before either fallback; and conflict-marked PS3
evidence performs no exact serial call even when `ps3_title_id` is supplied.
This test was intentionally neither created nor run by this quick task.

## Task Commit

- `21b2c7029` `fix(metadata): verhindere doppelte PS3-Serienabfrage`

## Files Modified

- `backend/handler/metadata/ss_handler.py` - applies conflict precedence before the PS3 exact serial provider call.

## Deviations from Plan

None. The plan executed exactly as written.

## Self-Check: PASSED

- The PS3 handler and Quick summary exist.
- Code commit `21b2c7029` exists in the repository history.
