---
quick_id: 261224-regression-test-contract-repair
title: Repair accepted-match regression contracts
status: complete
date: 2026-12-24
---

# Repair accepted-match regression contracts

## Outcome

Updated affected test contracts to model the accepted explicit provider
confirmation state and normal Axios response headers. Classic-payload tests
now distinguish selected provider links from merely displayed candidates.
Backend fixtures now provide the already-consumed `is_identified` field and
match the LaunchBox enabled probe. Steam inventory tests assert the accepted
role-correct policy: overview contains screenshots only, while automatic
backgrounds mix artwork and screenshots without duplicate IDs.

No production source changed. No browser, external provider, Dev database,
NAS, Portainer, deployment, merge, push, or release action ran.

## Verification

- `npm run test -- --run src/v2/components/Dialogs/MatchRomDialog.test.ts src/v2/components/MatchRom/classicMatch.test.ts` passed, 30 tests.
- The targeted guarded backend run for search, storage policy, and owned media
  passed its search and storage cases; after repairing the detached relation
  assertion, `tests/handler/database/test_rom_media.py` passed, 34 tests.
- Focused `trunk fmt`, `trunk check --no-fix`, and `git diff --check` passed.
