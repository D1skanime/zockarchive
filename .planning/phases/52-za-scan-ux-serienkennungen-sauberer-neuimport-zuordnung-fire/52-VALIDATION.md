# Phase 52 Validation Contract

This is the only pre-UAT evidence contract for Phase 52. It does not authorize
product tests, test-suite execution, Storybook, browser automation, deployment,
real NAS access, permanent stack changes, or source-ROM mutation.

## Allowed static evidence

- Scoped `trunk check` for each changed production/documentation path.
- `npm run typecheck` after the single Phase 52 OpenAPI generation in Plan 52-05.
- `npm run build` after changed frontend code and token generation only if token
  source changes.
- `git diff --check` and review of the generated OpenAPI diff.

## Allowed isolated runtime evidence

Use disposable local fixtures or controlled handler/endpoint invocations only.
They must not use a real library, NAS mount, production database, permanent
service stack, or browser automation. Record the command, sanitized inputs,
bounded response/output, and cleanup result for:

1. PS3 compact/hyphenated/bracketed/mixed-case serial title preparation through
   each existing provider path.
2. Exact catalog exclusion persistence plus matching `get_roms` and `count_roms`
   filtering for flat and nested logical candidates, including a failed-persist
   outcome that does not claim success.
3. One scan-originated version transition that permits classified recovery and
   one competing/manual transition that remains an ordinary conflict.
4. A manifest-authorized nested folder ZIP whose entries equal persisted safe
   destinations, without source access outside the fixture.

## Human UAT, recorded after implementation

The human, not automation, verifies desktop and xs scan configuration in dark
and light themes; mouse, touch, keyboard, and gamepad reachability; stale-match
notice versus competing conflict; catalog-removal wording and failure retention;
Firefox nested-folder attachment delivery; identified and unmatched placeholders;
and asynchronous owned-cleanup status. Record pending/failed/pass outcomes
honestly. Do not mark physical cleanup complete merely because its intent was
committed.

## Execution receipt, completed only with actual evidence

| Evidence item | Command or human check | Result | Notes / sanitized artifact |
|---|---|---|---|
| Scoped static checks | Scoped `trunk check` for each Phase 52 production change, plus `git diff --check` | pass | Plan 52 summaries record passing scoped checks; Plan 52-08 passed `trunk check` for the queue, dialog, and cover resolver with no new issues. |
| Generated contract, typecheck, and build | Plan 52-05 disposable OpenAPI generation, `npm run generate`, `npm run typecheck`, and Plan 52-08 `npm run build` | partial | Generated contract and build passed. The Phase 52-05 typecheck did not complete before the execution limit and is not claimed as passing. The Plan 52-08 build completed with pre-existing legacy `:deep`, third-party `eval`, and chunk-size warnings. |
| Isolated serial path | Disposable `uv run python -c` using `compute_file_name_no_tags` and `prepare_ps3_serial_title_term` | pass | Compact, hyphenated, bracketed, and mixed-case PS3 inputs each yielded `Uncharted 2 - Among Thieves`; the PS2 control was unchanged. No provider, library, NAS, database, or stack was used. |
| Isolated exclusion/read path | Scoped static and AST inspection recorded by Plan 52-03 | partial | Exact exclusion persistence and both `FSRomsHandler.get_roms` and `count_roms` filter call sites were statically verified. No disposable handler fixture was run, so the failed-persist runtime outcome remains pending. |
| Isolated transition classification | Disposable FastAPI OpenAPI projection recorded by Plan 52-05 | partial | The generated 409 schema references `RomVersionConflictDetail`; a controlled committed-scan versus competing-update runtime fixture was not run. |
| Isolated manifest ZIP | Disposable backend fixture attempt recorded by Plan 52-07 | blocked | Standalone backend initialization requires unavailable configuration and reached an existing package initialization cycle. No source, NAS, database, stack, or project file was changed. A normal isolated application harness must capture nested ZIP entries. |
| Human UAT | Human desktop/xs, theme, input, conflict, catalog, Firefox attachment, placeholder, and cleanup checks | pending | No browser automation was run. Firefox path preservation, both placeholder states, and asynchronous physical cleanup remain human acceptance work. |
