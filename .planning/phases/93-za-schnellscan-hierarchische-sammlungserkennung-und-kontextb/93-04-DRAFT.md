---
phase: 93
plan: "04"
type: execute
wave: 3
depends_on: ["93-03"]
files_modified: ["backend/handler/scan_mapping_inventory.py","backend/handler/scan_collection_discovery.py","backend/endpoints/sockets/scan_platform_identification.py","backend/endpoints/sockets/scan_platform_execution.py"]
autonomous: true
requirements: ["Job 261230-4d35, approved first-scope split"]
must_haves:
  truths:
    - "Unify preview count and scan identities"
  artifacts:
    - path: "backend/handler/scan_mapping_inventory.py"
      provides: "Unify preview count and scan identities"
  key_links:
    - from: "backend/handler/scan_mapping_inventory.py"
      to: "backend/handler/scan_collection_discovery.py"
      via: "existing mapping-bound scan contract"
---

<objective>
Unify preview count and scan identities. Deliver only the approved hierarchical detection scope.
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
<name>Task 1: Unify preview count and scan identities</name>
<files>backend/handler/scan_mapping_inventory.py, backend/handler/scan_collection_discovery.py, backend/endpoints/sockets/scan_platform_identification.py, backend/endpoints/sockets/scan_platform_execution.py</files>
<action>Wire the same hierarchy inventory into existing inventory, preview, selection, count and quick-scan execution paths before provider or learning resolution. Preserve the complete mapping-relative path in identity and selected scope, so equal names in separate folders cannot collide. Ensure direct ROMs enter the normal flat identification path and grouped games enter existing nested logic; region remains file-evidence based. The existing GET /api/storage/mappings/platforms/{platform_id}/preview reports direct file/directory counts, not scan candidates; preserve this storage-administration contract and expose a separate scan-specific inventory preview via the protected review router in 93-06. Define its shared service result now: mapping id/revision, scoped relative path, candidate full relative identities, classification/reason, complete flag, lower-bound count and continuation. Existing scan execution consumes that result through prepare_mapping_inventory and count_scan_inventory; selection supplies the normalized mapping-relative path to ScanOperationRequest.filesystem_scope_paths and the checkpoint. Scan-specific preview and selection must consume the same snapshot and reject stale revisions rather than substitute browseRoot or raw directory counts.</action>
<verify><automated>git diff --check; python -m compileall -q backend/handler backend/models backend/endpoints</automated></verify>
<done>The described contract is implemented conservatively, with bounded authority and no private data export.</done>
</task>

<task type="auto">
<name>Task 2: Integrate and verify unify preview count and scan identities</name>
<files>backend/handler/scan_mapping_inventory.py, backend/handler/scan_collection_discovery.py, backend/endpoints/sockets/scan_platform_identification.py, backend/endpoints/sockets/scan_platform_execution.py</files>
<action>Prevent mark_missing_roms and cleanup whenever the applicable inventory is partial or uncertain. Preserve explicit scoped scans and existing manual associations, surface conflicts rather than silently rebinding. Reuse unchanged work without additional hash or provider operations, and invalidate changed subtrees. Probe bounded GB examples through the existing identification boundary with provider calls replaced by local doubles. Update domain documentation affected by this plan in the same change. Record actual checks and any unexecuted cases in the wave report, including the Bausteine und Storybook section. After the story commit, the orchestrator runs ki-storybook-check for this wave before the next wave and commits its generated result with the wave report.</action>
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
At each wave end record commit, commands, result, dependencies, open cases and story inventory in WAVE-3-CHECKS.md. Run existing directly relevant checks or small isolated probes, never a full suite or new tests. The orchestrator executes the mandatory story counter for the wave and resolves missing stories before continuing. Human performs browser and Dev NAS UAT.
</verification>

<success_criteria>
The objective and task done criteria hold; no evidence is claimed without execution.
</success_criteria>

<output>
Create `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-04-SUMMARY.md` after execution.
</output>
