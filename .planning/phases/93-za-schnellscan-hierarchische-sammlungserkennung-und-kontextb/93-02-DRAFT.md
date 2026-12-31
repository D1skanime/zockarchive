---
phase: 93
plan: "02"
type: execute
wave: 1
depends_on: []
files_modified: ["backend/models/scan_folder_decision.py","backend/handler/scan_folder_decisions.py","backend/alembic/versions/0174_scan_folder_decisions.py"]
autonomous: true
requirements: ["Job 261230-4d35, approved first-scope split"]
must_haves:
  truths:
    - "Persist mapping-scoped decisions"
  artifacts:
    - path: "backend/models/scan_folder_decision.py"
      provides: "Persist mapping-scoped decisions"
  key_links:
    - from: "backend/models/scan_folder_decision.py"
      to: "backend/handler/scan_collection_discovery.py"
      via: "existing mapping-bound scan contract"
---

<objective>
Persist mapping-scoped decisions. Deliver only the approved hierarchical detection scope.
</objective>

<execution_context>
@/home/d1sk/.codex/get-shit-done/workflows/execute-plan.md
@/home/d1sk/.codex/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-CONTEXT.md
@CLAUDE.md
@AGENTS.md

Read earlier WAVE-*-CHECKS.md before execution. Each visible component and the whole page must have its story in the same plan and wave, with real component and synthetic states. Do not add tests before human UAT. Follow the code-size and domain documentation rules. Each plan runs in a fresh gsd-executor. No external provider, NAS mutation, full suite, browser or deployment.
</context>

<tasks>
<task type="auto">
<name>Task 1: Persist mapping-scoped decisions</name>
<files>backend/models/scan_folder_decision.py, backend/handler/scan_folder_decisions.py, backend/alembic/versions/0174_scan_folder_decisions.py</files>
<action>Implement an idempotent local decision lifecycle for collection, single_game and revoke, bound to mapping binding, normalized relative path, classifier version and complete structure fingerprint, actor and provenance. Extend the existing collection policy and lifecycle, not a competing policy; its existing model requires a parent ROM and selected child, so use a closely related decision model only where that contract cannot represent ordinary folders. Reuse existing mapping and permission policies; enforce uniqueness and collision checks and never export private path or choices. Revalidation after structural change returns uncertainty instead of applying stale decision. Resolve the next migration revision against current heads before creating it.</action>
<verify><automated>git diff --check; python -m compileall -q backend/handler backend/models backend/endpoints</automated></verify>
<done>The described contract is implemented conservatively, with bounded authority and no private data export.</done>
</task>

<task type="auto">
<name>Task 2: Integrate and verify persist mapping-scoped decisions</name>
<files>backend/models/scan_folder_decision.py, backend/handler/scan_folder_decisions.py, backend/alembic/versions/0174_scan_folder_decisions.py</files>
<action>Add the migration and focused persistence service, including audit/revocation and concurrency-safe repeated confirmation. Verify with compilation, migration static checks and an isolated database transaction only if existing harness allows it without touching Dev. Update domain documentation affected by this plan in the same change. Record actual checks and any unexecuted cases in the wave report, including the Bausteine und Storybook section. After the story commit, the orchestrator runs ki-storybook-check for this wave before the next wave and commits its generated result with the wave report.</action>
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
At each wave end record commit, commands, result, dependencies, open cases and story inventory in WAVE-1-CHECKS.md. Run existing directly relevant checks or small isolated probes, never a full suite or new tests. The orchestrator executes the mandatory story counter for the wave and resolves missing stories before continuing. Human performs browser and Dev NAS UAT.
</verification>

<success_criteria>
The objective and task done criteria hold; no evidence is claimed without execution.
</success_criteria>

<output>
Create `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-02-SUMMARY.md` after execution.
</output>
