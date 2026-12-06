---
quick_id: 261206-jdn
title: Add direct regression tests after Phase 60 live UAT approval
status: complete
created: 2026-12-06
job_id: 261205-f3bf
allowed_changes:
  - backend/tests/handler/metadata/test_libretro_handler.py
  - backend/tests/adapters/test_scan_provider_diagnostics.py
  - backend/tests/endpoints/sockets/test_scan_inventory_count.py
  - backend/tests/endpoints/sockets/test_scan.py
  - frontend/src/v2/views/Settings/ScanSettings.test.ts
  - frontend/src/v2/components/Settings/ScanSettingsForm.test.ts
  - .planning/quick/261206-jdn-post-uat-direct-tests/261206-jdn-PLAN.md
  - .planning/quick/261206-jdn-post-uat-direct-tests/261206-jdn-SUMMARY.md
  - .planning/STATE.md
forbidden_changes:
  - backend/** (except the four listed test files)
  - frontend/src/** (except the two listed test files)
  - product-code changes
  - test weakening
  - click, mouse, browser, end-to-end, or snapshot tests
  - full test suites
must_haves:
  truths:
    - "A Libretro listing 404 produces the existing provider-unavailable warning path, while a valid empty listing remains a no-match result."
    - "A ROM-targeted scan reports only selected ROMs and cannot inspect, publish, reconcile, checkpoint, or mark unrelated ROMs or firmware."
    - "Scan Settings keeps loading, save, reset, dirty, error, route-leave, and unload behavior in its parent view; the extracted form only mutates the parent-owned form through its declared bindings."
  artifacts:
    - path: backend/tests/handler/metadata/test_libretro_handler.py
      provides: "Libretro listing result and preserved-fallback regression coverage"
    - path: backend/tests/adapters/test_scan_provider_diagnostics.py
      provides: "Provider-warning classification coverage for a Libretro 404"
    - path: backend/tests/endpoints/sockets/test_scan_inventory_count.py
      provides: "Selected-ROM total coverage"
    - path: backend/tests/endpoints/sockets/test_scan.py
      provides: "Selected-ROM write and reconciliation fence coverage"
    - path: frontend/src/v2/views/Settings/ScanSettings.test.ts
      provides: "Parent-owned Settings lifecycle and persistence behavior coverage"
    - path: frontend/src/v2/components/Settings/ScanSettingsForm.test.ts
      provides: "Extracted form presentation and binding behavior coverage"
  key_links:
    - from: backend/adapters/services/libretro_thumbnails.py
      to: utils.provider_diagnostics.ProviderUnavailable
      via: "404 conversion followed by report_provider_fault"
      pattern: "ProviderUnavailable.*404|404.*ProviderUnavailable"
    - from: backend/endpoints/sockets/scan_platform_execution.py
      to: handler.database.db_rom_handler.get_roms_scalar
      via: "selected-ROM total calculation"
      pattern: "requested_rom_ids|get_roms_scalar"
    - from: frontend/src/v2/views/Settings/ScanSettings.vue
      to: frontend/src/v2/components/Settings/ScanSettingsForm.vue
      via: "parent-owned reactive form and canEdit props"
      pattern: "ScanSettingsForm.*form.*can-edit"
---

# Post-UAT direct regression tests

## Scope and non-negotiable boundary

Live UAT for Phase 60 and the Scan Settings extraction is approved. This quick
task adds focused regression tests only. Product sources, production styles,
generated contracts, stories, fixtures, configuration, and existing assertions
must not be changed or weakened. If any requested behavior cannot be tested
without changing production code, stop and report `KI-STATUS: BLOCKED` instead
of making that change.

The current job is ZockArchive (`ki/za-261205-f3bf`), not Team4S. The
Team4S-only Storybook follow-up therefore does not apply. `ScanSettingsForm` is
an existing Settings feature composite, not a newly introduced `R*` primitive;
no Storybook story is planned here.

Only the exact test files listed in frontmatter may be created or edited. The
implementation must use direct function, handler, hook, and emitted-binding
tests. It must not use `trigger("click")`, pointer/mouse simulation, browser
automation, snapshots, or a full suite.

<tasks>

<task type="auto">
  <name>Task 1: Cover Libretro provider failure semantics and targeted scan boundaries</name>
  <files>backend/tests/handler/metadata/test_libretro_handler.py, backend/tests/adapters/test_scan_provider_diagnostics.py, backend/tests/endpoints/sockets/test_scan_inventory_count.py, backend/tests/endpoints/sockets/test_scan.py</files>
  <action>Add direct async/unit tests around the already-shipped Phase-60 seams. In `test_libretro_handler.py`, inject the existing aiohttp-session and Redis doubles to assert that `fetch_listing` returns `None`, calls the provider-fault reporter with `ProviderUnavailable`, and does not cache a 404 listing; retain an explicit valid-empty-list assertion so empty is not reclassified as an outage. Exercise the handler result path with an existing cached or supplied matching listing and a failed optional listing so the retained prior/fallback media contract is asserted without live provider I/O. In `test_scan_provider_diagnostics.py`, extend the existing `bind_metadata_results` plus `observe_provider_fetch` contract specifically for a Libretro HTTP 404, asserting one affected-game warning with `metadata_provider_unavailable`, not a normal no-match.

In `test_scan_inventory_count.py`, use the existing direct `scan_platforms` seam to assert `roms_ids=[selected_id]` makes `ScanStats.total_roms` equal the selected database ROM count even when the platform inventory is larger; preserve the existing collection-scope tests. In `test_scan.py`, add or extend the closest `_identify_platform` fixture so selected and unselected filesystem entries are both present. Assert that only the selected identity reaches `_identify_rom` or the pre-existing direct checkpoint/publish seam, while unselected entries do not reach `inspect_discovered_game`, missing-ROM reconciliation, missing-firmware reconciliation, restore/presence mutations, or checkpoint recording. Cover legacy/mapping candidates only insofar as the current branch's two-stage selected-ID fence permits selected rebinding and rejects unrelated identities. Do not mock away the behavior being asserted, call real filesystem/provider services, or relax existing selected-scan checks.</action>
  <verify><automated>cd backend && uv run pytest tests/handler/metadata/test_libretro_handler.py tests/adapters/test_scan_provider_diagnostics.py tests/endpoints/sockets/test_scan_inventory_count.py tests/endpoints/sockets/test_scan.py -q</automated></verify>
  <done>Direct tests distinguish Libretro 404 outage from a valid empty listing, retain the provider-warning contract, bound totals to selected IDs, and demonstrate that nonselected ROM and firmware records cannot enter scan writes, publication/reconciliation, or checkpoint paths.</done>
</task>

<task type="auto">
  <name>Task 2: Cover Scan Settings ownership and extracted-form bindings without UI interaction simulation</name>
  <files>frontend/src/v2/views/Settings/ScanSettings.test.ts, frontend/src/v2/components/Settings/ScanSettingsForm.test.ts</files>
  <action>Create focused Vitest files beside the parent view and form composite. Mock the config/auth Pinia stores, `configApi.updateScanSettings`, snackbar, confirmation composable, router leave registration, and window listeners before importing the view. Mount or shallow-mount only to obtain the component instance and declared child props, then invoke exposed handler paths or emitted child model updates directly rather than clicking controls. Assert load success and load failure state transitions; payload mapping for save; save success updates the parent snapshot, refreshes config, and reports success; save failure leaves dirty state intact, clears saving, and reports the mapped error; reset restores the loaded config; non-writable/missing permission prevents pending-edit confirmation; writable dirty state routes through the registered leave callback and `beforeunload`; unmount removes the listener. Do not assert markup snapshots or drive `ZABtn`/DOM clicks.

For `ScanSettingsForm`, pass one reactive `ScanForm` object and use lightweight stubs for child Settings components and `ZASelect`. Assert that the composite passes its exact parent object and `canEdit` value through to its declared priority/toggle/select consumers, that changing the `ZASelect` stub by directly emitting `update:modelValue` updates only `form.media`, and that disabled/conditional props derive from `canEdit`, `coverEnabled`, `screenshotEnabled`, `manualEnabled`, and `gamelistExport`. Verify provider/media option roles remain separated (especially title screen versus screenshot) through the select item props. The test must prove presentation consumption of parent-owned state, not duplicate dirty, API, store, or persistence behavior in the form.</action>
  <verify><automated>cd frontend && npm run test -- src/v2/views/Settings/ScanSettings.test.ts src/v2/components/Settings/ScanSettingsForm.test.ts</automated></verify>
  <done>The parent view's direct lifecycle and persistence behavior is covered, the extracted component has only presentation/binding coverage, and neither test uses click/mouse simulation or snapshots.</done>
</task>

<task type="auto">
  <name>Task 3: Record narrow verification and complete the quick-task artifacts</name>
  <files>.planning/quick/261206-jdn-post-uat-direct-tests/261206-jdn-SUMMARY.md, .planning/STATE.md</files>
  <action>After only the Task-1 backend command and the Task-2 frontend command are green, write the quick summary with the precise test files, named behavior/error paths, commands, exit results, and the explicit statement that no full suite, browser/UAT rerun, provider request, or Storybook work was executed. Record that Team4S Storybook work is inapplicable because this is a ZA job and no new primitive was introduced. Update only the Quick Tasks Completed entry in `STATE.md`. Before committing, inspect `git diff --check`, `git diff --name-only`, and the staged diff to confirm every non-planning file is one of the six allowed test paths and that no production file changed. Commit the test and planning artifacts on `ki/za-261205-f3bf` using a concise German message; do not push or merge.</action>
  <verify><automated>git diff --check && git diff --name-only | rg '^(backend/tests/(handler/metadata/test_libretro_handler.py|adapters/test_scan_provider_diagnostics.py|endpoints/sockets/test_scan_inventory_count.py|endpoints/sockets/test_scan.py)|frontend/src/v2/(views/Settings/ScanSettings.test.ts|components/Settings/ScanSettingsForm.test.ts)|\.planning/(quick/261206-jdn-post-uat-direct-tests/|STATE\.md))$'</automated></verify>
  <done>The summary and state accurately record limited test execution, the final diff contains only allowed test/planning artifacts, and the branch contains one atomic tests-only quick-task commit.</done>
</task>

</tasks>

## Targeted execution order

1. `cd backend && uv run pytest tests/handler/metadata/test_libretro_handler.py tests/adapters/test_scan_provider_diagnostics.py tests/endpoints/sockets/test_scan_inventory_count.py tests/endpoints/sockets/test_scan.py -q`
2. `cd frontend && npm run test -- src/v2/views/Settings/ScanSettings.test.ts src/v2/components/Settings/ScanSettingsForm.test.ts`
3. `git diff --check` and the frontmatter allow-list command in Task 3.

Do not run `pytest` without explicit files, `npm run test` without explicit
files, Trunk, a build, Playwright, Storybook, or any provider/network call.

## Success criteria

- Tests cover behavior introduced by commits `435986a0d` and `1d5393c6e` at
  direct function/handler/component-boundary level.
- Assertions include arguments, state transitions, warning/error paths, and
  negative assertions for nonselected writes and reconciliation.
- The test diff is constrained to test and `.planning` files.
- No live UAT, product edit, or broad regression suite is performed here.
