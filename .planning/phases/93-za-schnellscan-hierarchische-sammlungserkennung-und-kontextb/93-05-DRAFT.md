---
phase: 93
plan: "05"
type: execute
wave: 4
depends_on: ["93-04"]
files_modified: ["backend/handler/scan_folder_correction.py","backend/handler/scan_collection_finalize.py","backend/endpoints/scan_operations.py","backend/endpoints/responses/scan_operations.py"]
autonomous: true
requirements: ["Job 261230-4d35, approved first-scope split"]
must_haves:
  truths:
    - "Add guarded correction preview and rollback"
  artifacts:
    - path: "backend/handler/scan_folder_correction.py"
      provides: "Add guarded correction preview and rollback"
  key_links:
    - from: "backend/handler/scan_folder_correction.py"
      to: "backend/handler/scan_collection_discovery.py"
      via: "existing mapping-bound scan contract"
---

<objective>
Add guarded correction preview and rollback. Deliver only the approved hierarchical detection scope.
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
<name>Task 1: Add guarded correction preview and rollback</name>
<files>backend/handler/scan_folder_correction.py, backend/handler/scan_collection_finalize.py, backend/endpoints/scan_operations.py, backend/endpoints/responses/scan_operations.py</files>
<action>Extend the existing protected scan-operation and collection promotion lifecycle to preview correction of a wrongly indexed container, including affected entries, retained metadata, user data, identity and region conflicts. Require an explicit current fingerprint, mapping binding, permission and confirmation; never automatically split manually maintained entries or confirm child identities. Preserve parent and its metadata/user data in a reversible transaction, prevent duplicate or overlapping children, and expose per-item conflicts. Do not call CatalogLifecycleHandler.remove_from_catalog for a reversible correction: it deletes ROM and relation rows and schedules owned-media cleanup. Keep the original parent row and all related rows and assets intact behind a correction-specific suppression record, with mapping, incarnation, fingerprint, actor, exact created-child identifiers and expected revisions. Integrate suppression into catalog list/search and scan reconciliation through the existing shared query boundaries, not a parallel lifecycle; block correction if an entry point cannot honor suppression. Rollback locks parent, suppression and affected child identities, restores visibility, and removes only correction-created children that remain unchanged and have no later user data; otherwise return a conflict without mutation. Preview both suppression and rollback using the same immutable revision-bound operation token.</action>
<verify><automated>git diff --check; python -m compileall -q backend/handler backend/models backend/endpoints</automated></verify>
<done>The described contract is implemented conservatively, with bounded authority and no private data export.</done>
</task>

<task type="auto">
<name>Task 2: Integrate and verify add guarded correction preview and rollback</name>
<files>backend/handler/scan_folder_correction.py, backend/handler/scan_collection_finalize.py, backend/endpoints/scan_operations.py, backend/endpoints/responses/scan_operations.py</files>
<action>Existing promotion audit is not a rollback implementation. Implement idempotent rollback with optimistic checks that restore metadata, notes, user relations, collection links and screenshots without touching source files or erasing later user edits; report conflicts instead of overwriting. Retain existing audit-size limits and fail safely if a complete restoration cannot be guaranteed. Verify with bounded local transaction probes using existing fixtures and no external services, including repeated execution and rollback. Update domain documentation affected by this plan in the same change. Record actual checks and any unexecuted cases in the wave report, including the Bausteine und Storybook section. After the story commit, the orchestrator runs ki-storybook-check for this wave before the next wave and commits its generated result with the wave report.</action>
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
At each wave end record commit, commands, result, dependencies, open cases and story inventory in WAVE-4-CHECKS.md. Run existing directly relevant checks or small isolated probes, never a full suite or new tests. The orchestrator executes the mandatory story counter for the wave and resolves missing stories before continuing. Human performs browser and Dev NAS UAT.
</verification>

<success_criteria>
The objective and task done criteria hold; no evidence is claimed without execution.
</success_criteria>

<output>
Create `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-05-SUMMARY.md` after execution.
</output>
