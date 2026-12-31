---
phase: 93
plan: "06"
type: execute
wave: 4
depends_on: ["93-04"]
files_modified: ["backend/endpoints/scan_folder_review.py","backend/endpoints/responses/scan_folder_review.py","backend/main.py","backend/handler/scan_folder_decisions.py"]
autonomous: true
requirements: ["Job 261230-4d35, approved first-scope split"]
must_haves:
  truths:
    - "Expose protected structural review"
  artifacts:
    - path: "backend/endpoints/scan_folder_review.py"
      provides: "Expose protected structural review"
  key_links:
    - from: "backend/endpoints/scan_folder_review.py"
      to: "backend/handler/scan_collection_discovery.py"
      via: "existing mapping-bound scan contract"
---

<objective>
Expose protected structural review. Deliver only the approved hierarchical detection scope.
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
<name>Task 1: Expose protected structural review</name>
<files>backend/endpoints/scan_folder_review.py, backend/endpoints/responses/scan_folder_review.py, backend/handler/scan_folder_decisions.py</files>
<action>Add bounded read and command interfaces within the existing scan review authorization and mapping-scope contract. Return reason, subtree extent, incomplete state, impacted structural cases and independent unresolved identity or region conflicts. Accept collection, single game, later and revocation, with server-side revalidation of binding and fingerprint. Repeated requests must not generate learning evidence or duplicate writes. Register the new router in backend/main.py under /api, following scan_operations_router. Provide GET /scan-folder-review/inventory for mapping id, revision, optional scope and continuation, returning the 93-04 scan-specific inventory contract; POST /scan-folder-review/decisions for collection, single_game or later; POST /scan-folder-review/decisions/{id}/revoke; POST /scan-folder-review/corrections/preview, /confirm, /rollback-preview and /rollback. Use Scope.TASKS_RUN and the existing ROMS DELETE permission for correction/rollback, enforce per-mapping ownership and request-key idempotency, and return stale revision or evidence as 409. All mutations consume the server-generated preview token and fingerprint; never accept unchecked absolute paths.</action>
<verify><automated>git diff --check; python -m compileall -q backend/handler backend/models backend/endpoints</automated></verify>
<done>The described contract is implemented conservatively, with bounded authority and no private data export.</done>
</task>

<task type="auto">
<name>Task 2: Integrate and verify expose protected structural review</name>
<files>backend/endpoints/scan_folder_review.py, backend/endpoints/responses/scan_folder_review.py, backend/handler/scan_folder_decisions.py</files>
<action>Keep all raw private structure local; never extend community payloads. Regenerate backend-owned frontend API types using the established local generation path. Check authorization and stale conflict handling with existing targeted checks or isolated probes; document any unavailable check honestly. Update domain documentation affected by this plan in the same change. Record actual checks and any unexecuted cases in the wave report, including the Bausteine und Storybook section. After the story commit, the orchestrator runs ki-storybook-check for this wave before the next wave and commits its generated result with the wave report.</action>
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
Create `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-06-SUMMARY.md` after execution.
</output>
