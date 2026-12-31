---
phase: 93
plan: "07"
type: execute
wave: 5
depends_on: ["93-05","93-06"]
files_modified: ["frontend/src/v2/components/Scan/FolderStructureReview.vue","frontend/src/v2/components/Scan/FolderStructureReview.stories.ts","frontend/src/v2/data/scanFolderReview.ts","frontend/src/v2/composables/useScanFolderReview.ts","frontend/src/locales"]
autonomous: true
requirements: ["Job 261230-4d35, approved first-scope split"]
must_haves:
  truths:
    - "Present structure decisions and reversible corrections"
  artifacts:
    - path: "frontend/src/v2/components/Scan/FolderStructureReview.vue"
      provides: "Present structure decisions and reversible corrections"
  key_links:
    - from: "frontend/src/v2/components/Scan/FolderStructureReview.vue"
      to: "backend/handler/scan_collection_discovery.py"
      via: "existing mapping-bound scan contract"
---

<objective>
Present structure decisions and reversible corrections. Deliver only the approved hierarchical detection scope.
</objective>

<execution_context>
@/home/d1sk/.codex/get-shit-done/workflows/execute-plan.md
@/home/d1sk/.codex/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-CONTEXT.md
@.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-UI-SPEC.md
@CLAUDE.md
@AGENTS.md

Read earlier WAVE-*-CHECKS.md before execution. Each visible component and the whole page must have its story in the same plan and wave, with real component and synthetic states. Do not add tests before human UAT. Follow the code-size and domain documentation rules. Each plan runs in a fresh gsd-executor. No external provider, NAS mutation, full suite, browser or deployment.
</context>

<tasks>
<task type="auto">
<name>Task 1: Present structure decisions and reversible corrections</name>
<files>frontend/src/v2/components/Scan/FolderStructureReview.vue, frontend/src/v2/components/Scan/FolderStructureReview.stories.ts, frontend/src/locales</files>
<action>Follow 93-UI-SPEC.md. Search existing v2 lib, shared components and stories first and reuse the appropriate primitives. Create a focused review component with reasons, affected scope, collection, one game, later, revoke and correction preview/rollback; make conflicts and incomplete inventories explicit, guard destructive actions and preserve existing permissions. Provide accessible keyboard/gamepad flow, mobile layout, readable long names and no actionable mutation controls to read-only users. Add its story in this same task covering normal, empty, long/many and error states with invented data.</action>
<verify><automated>git diff --check; python -m compileall -q backend/handler backend/models backend/endpoints</automated></verify>
<done>The described contract is implemented conservatively, with bounded authority and no private data export.</done>
</task>

<task type="auto">
<name>Task 2: Integrate and verify present structure decisions and reversible corrections</name>
<files>frontend/src/v2/components/Scan/FolderStructureReview.vue, frontend/src/v2/components/Scan/FolderStructureReview.stories.ts, frontend/src/locales</files>
<action>Consume generated backend types and localize user-visible strings. Record every affected shared component user and whether it changes; avoid changes outside this section. Typecheck and locale checks; no browser or new behavior tests. Update domain documentation affected by this plan in the same change. Record actual checks and any unexecuted cases in the wave report, including the Bausteine und Storybook section. After the story commit, the orchestrator runs ki-storybook-check for this wave before the next wave and commits its generated result with the wave report. Create scanFolderReview.ts as typed adapter for each route in 93-06 and useScanFolderReview.ts as owner of mapping/revision, inventory pages, loading, errors, selected folder and preview tokens. Expose load, continue, choose, defer, revoke, correctionPreview, correctionConfirm, rollbackPreview and rollback actions. Component receives explicit state and emits those actions, keeping it renderable with synthetic story props; reload after successful mutations and discard tokens when mapping, revision or fingerprint changes. Never silently retry mutations or persist stale selections.</action>
<verify><automated>git diff --check</automated></verify>
<done>Actual relevant checks are recorded without claiming unperformed verification, and documentation matches the implementation.</done>
</task>
</tasks>

<threat_model>
| Boundary | Threat | Disposition |
|---|---|---|
| User input to mapping filesystem | Traversal or unauthorized access | Mitigate with mapping-bound safe read context and permission checks. |
| Cached inventory to mutation | Stale or incomplete evidence | Mitigate with binding, fingerprint, revision and completeness checks; fail closed. |
| Local decisions to community | Private path leakage | Mitigate by keeping all folder decisions local. |
</threat_model>

<verification>
At each wave end record commit, commands, result, dependencies, open cases and story inventory in WAVE-5-CHECKS.md. Run existing directly relevant checks or small isolated probes, never a full suite or new tests. The orchestrator executes the mandatory story counter for the wave and resolves missing stories before continuing. Human performs browser and Dev NAS UAT.
</verification>

<success_criteria>
The objective and task done criteria hold; no evidence is claimed without execution.
</success_criteria>

<output>
Create `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-07-SUMMARY.md` after execution.
</output>
