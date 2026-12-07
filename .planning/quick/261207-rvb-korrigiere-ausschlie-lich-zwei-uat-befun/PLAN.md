---
quick_id: 261207-rvb
status: in-progress
type: quick
branch: ki/za-261207-60f7
base_head: 64d8eaa75
---

# Correct only two UAT-reviewed regression-test contracts

## Goal

Preserve the accepted ScreenScraper rejection boundary and the recovered
checkpoint's existing test-identity universe with test-local corrections only.
No product behavior, checkpoint artifact, skip, browser, provider, Docker, or
full-suite action is in scope.

## Guardrails

- Modify only the two named test files and this Quick task's planning/summary
  artifacts. Do not change application, generated, locale, fixture-baseline,
  ki-run, or regression-checkpoint files.
- Rename exactly one existing backend identity from
  `test_update_rom_ss_id_persists_when_handler_disabled` to
  `test_update_rom_rejects_unconfirmed_ss_id`. It is the sole audit mapping;
  do not rename or remove any passing identity.
- Keep the negative ScreenScraper fixture as `SSRom(ss_id=None)`. The test
  must retain lookup verification, return HTTP 200 with `ss_id` null, retain
  any already persisted non-ScreenScraper provider IDs, and remain distinct
  from title-confirmed positive ScreenScraper tests.
- Move, rather than remove, the Hero authority assertions. Integrate them in
  the existing test named `final active v2 semantic mutation closure inventories
  every production v2 module and reachable API service`; remove the separately
  introduced `classifies active Hero selection as an owned database mutation`
  identity after its assertions are part of that existing test.
- Run only the two exact affected targets through their existing targeted
  adapters. Do not start a full frontend, backend, or ki-run suite and do not
  add a skip, fixture type, browser harness, or product change.

## Execution plan

1. **Restore the ScreenScraper negative endpoint contract.**
   - File: `backend/tests/endpoints/roms/test_rom.py`.
   - Rename the single outdated disabled-handler test to
     `test_update_rom_rejects_unconfirmed_ss_id`. Restore its mock response to
     `SSRom(ss_id=None)` and update its docstring/assertions to express the
     accepted safe result: the endpoint consults ScreenScraper, responds with
     HTTP 200, stores no requested SS association (`ss_id is None`), and does
     not destroy independently existing provider IDs on the ROM. Keep the
     separate recognized-title positive test unchanged.
   - Verify only the renamed target with the existing Phase34 MariaDB adapter:
     `python3 backend/tools/phase34.py backend --dialect mariadb --timeout 300 tests/endpoints/roms/test_rom.py::TestUpdateMetadataIDs::test_update_rom_rejects_unconfirmed_ss_id`.
   - Done: the one open checkpoint key has the authorised old-to-new mapping;
     unconfirmed SS IDs are demonstrably rejected while confirmed title matches
     remain separately covered.

2. **Keep Hero authority coverage inside the recovered frontend identity.**
   - File: `frontend/src/v2/sourceMutationInventory.test.ts`.
   - Merge the existing Hero `PUT /roms/{rom_id}/media/hero` assertions for
     `WRITE`, `database`, and `forbidden: false` into the pre-existing semantic
     closure test named above, where the production-module inventory is already
     traversed. Remove only the separately added Hero-specific `it` wrapper.
     Retain the assertions and fail-closed mutation classification behavior.
   - Verify only the existing closure target using Vitest's exact test-name
     filter: `cd frontend && npm exec vitest run src/v2/sourceMutationInventory.test.ts -t "final active v2 semantic mutation closure inventories every production v2 module and reachable API service"`.
   - Done: Hero selection retains its authority contract, but the targeted run
     creates no additional identity outside the recovered 1,894-case universe.

3. **Record the targeted test-only correction.**
   - Files: `.planning/quick/261207-rvb-korrigiere-ausschlie-lich-zwei-uat-befun/SUMMARY.md`
     and `.planning/STATE.md`.
   - Record the exact one-to-one backend key rename, that the Hero assertions
     moved into the named existing closure test, both targeted adapter results,
     and the unchanged recovered counts: 1,869 frontend passes plus 25 open
     identities, 5,540 backend passes plus 10 open identities, and exactly ten
     historical baseline skips before the pending ki-run resume. Inspect the
     final diff and run `git diff --check`; commit only test and Quick artifact
     changes with a concise German message.
   - Done: the summary is honest about scoped evidence and does not claim a
     complete regression, browser check, or checkpoint rewrite.

## Acceptance

- One existing negative ScreenScraper test is renamed to the supplied new key
  and proves lookup plus safe rejection, without replacing a positive match.
- Hero authority assertions survive inside the supplied pre-existing frontend
  closure identity, with no extra `it` identity.
- No product source, skip, generated artifact, external provider, runtime data,
  browser automation, or full regression changes.
