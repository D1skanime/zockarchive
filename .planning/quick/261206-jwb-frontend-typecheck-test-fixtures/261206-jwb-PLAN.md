---
quick_id: 261206-jwb
title: Repair Phase 60 post-UAT test fixture type contracts
status: complete
job_id: 261205-f3bf
---

# Quick Task: Repair new frontend test type errors

Quality Gate Round 1 identified new `vue-tsc` errors only in the two Phase 60
post-UAT test files. Correct their fixture and stub typing without touching
product sources or weakening assertions.

<tasks>

<task type="auto">
  <name>Type the direct component stubs and partial config fixture correctly</name>
  <files>frontend/src/v2/components/Settings/ScanSettingsForm.test.ts, frontend/src/v2/views/Settings/ScanSettings.test.ts</files>
  <action>Replace the untyped component-wrapper prop reads with typed DOM-stub data assertions that preserve the same select value and disabled-state contract. Mark the deliberately partial mocked config fixture as an explicit unknown-to-Config test double, retaining all existing assertions. Do not alter runtime components, test behavior, or expected values.</action>
  <verify><automated>cd frontend &amp;&amp; npm run typecheck &amp;&amp; npm run test -- src/v2/views/Settings/ScanSettings.test.ts src/v2/components/Settings/ScanSettingsForm.test.ts</automated></verify>
  <done>The two reported TS2345 and TS2352 categories are absent while the focused direct tests remain green.</done>
</task>

<task type="auto">
  <name>Record the focused quality-gate repair</name>
  <files>.planning/quick/261206-jwb-frontend-typecheck-test-fixtures/261206-jwb-SUMMARY.md, .planning/STATE.md</files>
  <action>Record exact typecheck and focused-test evidence. Do not run broad suites, browser automation, or services.</action>
  <verify><automated>git diff --check</automated></verify>
  <done>The tests-only type repair and GSD artifacts are committed atomically.</done>
</task>
</tasks>
