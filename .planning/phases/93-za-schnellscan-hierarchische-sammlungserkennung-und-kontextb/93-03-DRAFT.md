---
phase: 93
plan: "03"
type: execute
wave: 2
depends_on: ["93-01","93-02"]
files_modified: ["backend/handler/scan_collection_discovery.py","backend/handler/scan_folder_inventory.py","backend/handler/scan_inventory_contracts.py"]
autonomous: true
requirements: ["Job 261230-4d35, approved first-scope split"]
must_haves:
  truths:
    - "Build bounded resumable hierarchy inventory"
  artifacts:
    - path: "backend/handler/scan_collection_discovery.py"
      provides: "Build bounded resumable hierarchy inventory"
  key_links:
    - from: "backend/handler/scan_collection_discovery.py"
      to: "backend/handler/scan_collection_discovery.py"
      via: "existing mapping-bound scan contract"
---

<objective>
Build bounded resumable hierarchy inventory. Deliver only the approved hierarchical detection scope.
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
<name>Task 1: Build bounded resumable hierarchy inventory</name>
<files>backend/handler/scan_collection_discovery.py, backend/handler/scan_folder_inventory.py, backend/handler/scan_inventory_contracts.py</files>
<action>Implement a mapping-bound traversal using MappingReadContext and existing safe open primitives. Traverse confirmed or confidently classified collections, stop at games and ambiguous nodes; yield flat direct files and nested game groups with full mapping-relative identity. Use paged bounded listings, work and memory budgets and a resumable cursor without fixed semantic depth. Expose incomplete status and stable fingerprints per subtree; never follow links outside mapping. Reuse unchanged snapshots only when their evidence is valid and revisit changed branches. Do not assume directory mtime proves recursive freshness: recheck each previously traversed directory's bounded listing and directory metadata, binding and classifier version, and invalidate the affected ancestor on a child change. Reuse per-game scan baselines only after the corresponding local evidence is checked; a missing reliable proof yields partial or refresh_required rather than reuse. Persist a revision-bound continuation and queue; budget exhaustion or unreadability stays incomplete across resume and cannot authorize reconciliation.</action>
<verify><automated>git diff --check; python -m compileall -q backend/handler backend/models backend/endpoints</automated></verify>
<done>The described contract is implemented conservatively, with bounded authority and no private data export.</done>
</task>

<task type="auto">
<name>Task 2: Integrate and verify build bounded resumable hierarchy inventory</name>
<files>backend/handler/scan_collection_discovery.py, backend/handler/scan_folder_inventory.py, backend/handler/scan_inventory_contracts.py</files>
<action>Return a common immutable result carrying candidates, pending reasons, completeness, continuation and mapping scope. Revalidate mapping revision on resume. Do not treat a cached root as proof that descendants are unchanged; establish subtree freshness explicitly. Reuse confirmed decisions only for the same unchanged folder. Verify with bounded temporary synthetic listings and unsafe-path attempts, without provider calls or new tests. Update domain documentation affected by this plan in the same change. Record actual checks and any unexecuted cases in the wave report, including the Bausteine und Storybook section. After the story commit, the orchestrator runs ki-storybook-check for this wave before the next wave and commits its generated result with the wave report.</action>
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
At each wave end record commit, commands, result, dependencies, open cases and story inventory in WAVE-2-CHECKS.md. Run existing directly relevant checks or small isolated probes, never a full suite or new tests. The orchestrator executes the mandatory story counter for the wave and resolves missing stories before continuing. Human performs browser and Dev NAS UAT.
</verification>

<success_criteria>
The objective and task done criteria hold; no evidence is claimed without execution.
</success_criteria>

<output>
Create `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-03-SUMMARY.md` after execution.
</output>
