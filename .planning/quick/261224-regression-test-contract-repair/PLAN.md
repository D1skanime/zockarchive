---
quick_id: 261224-regression-test-contract-repair
title: Repair accepted-match regression contracts
status: in_progress
created: 2026-12-24
scope: gate-11-open-regressions
depends_on:
  - 261224-accepted-uat-logic-tests
---

# Repair accepted-match regression contracts

## Confirmed context

The post-approval full regression run found 12 frontend-unit and 11 MariaDB
failures compared with main. The reported failures follow accepted changes to
manual-match provider confirmation, automatic media selection, and bounded
provider search. The prior focused backend tests passed, but broader fixtures
and frontend dialog contracts still encode old calls or assumptions.

## Steps

1. Compare the MatchRom dialog and classic-match payload tests with the
   accepted provider-selection contract. Update test setup only where it still
   omits an explicit confirmed provider, preserving assertions for retries,
   ordering, locale capture, and cover independence.
2. Update backend test doubles to match the explicit first-identification
   property and the current LaunchBox enabled probe signature. Repair Steam
   placement expectations only where the new accepted automatic background
   policy supersedes the old single-placement assumption.
3. Run only the two frontend and four backend files named by the gate, plus
   focused static checks. Do not run complete suites, browser automation,
   providers, Dev DB, NAS, Portainer, or deployment.
4. Record the evidence, update state, inspect the staged diff, and commit.

## Acceptance criteria

- All 23 named gate failures are addressed without weakening their behavior
  assertions.
- Existing selection and retry tests explicitly model a user-confirmed
  provider when invoking the changed match contract.
- Test doubles contain the same ROM identity attributes consumed by the
  accepted production path.
- Only the reported frontend/backend files and new quick artifacts are run.
