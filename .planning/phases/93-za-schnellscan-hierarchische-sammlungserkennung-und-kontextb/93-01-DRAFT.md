---
phase: 93
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified: ["backend/handler/scan_folder_classification.py","backend/handler/filesystem/roms_handler.py"]
autonomous: true
requirements: ["Job 261230-4d35, approved first-scope split"]
must_haves:
  truths:
    - "Classify folder structures conservatively"
  artifacts:
    - path: "backend/handler/scan_folder_classification.py"
      provides: "Classify folder structures conservatively"
  key_links:
    - from: "backend/handler/scan_folder_classification.py"
      to: "backend/handler/scan_collection_discovery.py"
      via: "existing mapping-bound scan contract"
---

<objective>
Classify folder structures conservatively. Deliver only the approved hierarchical detection scope.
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
<name>Task 1: Classify folder structures conservatively</name>
<files>backend/handler/scan_folder_classification.py, backend/handler/filesystem/roms_handler.py</files>
<action>Create a pure platform-aware classification contract with collection, single_game, uncertain, explicit reasons and evidence, consuming mapping-authorized directory observations. Recognize independent primary ROMs and distinct child structures; preserve verified m3u/cue/gdi sets, multidisc, PS3 layouts and PC installers with payload using existing platform grouping policies. Never use name or count alone, never infer region, treat conflicting or small mixed evidence as uncertain. Identify actual existing grouping functions before integration and reuse them. Reuse filesystem/disc_grouping.py only for its existing Dreamcast archive rule. Add a bounded descriptor reader using MappingReadContext: cap descriptor bytes and reference count, parse M3U entries, CUE FILE references and GDI track references, reject absolute, parent-traversal, symlink-escaping, missing, duplicate-conflicting or unreadable references. Verified references form one protected group; malformed, overlapping or mixed independent groups are uncertain rather than split. Identify PS3_GAME/PARAM.SFO through existing mapping-safe evidence handling and PC payload through pc_scan_inventory. A valid protected group prevents traversal of its payload.</action>
<verify><automated>git diff --check; python -m compileall -q backend/handler backend/models backend/endpoints</automated></verify>
<done>The described contract is implemented conservatively, with bounded authority and no private data export.</done>
</task>

<task type="auto">
<name>Task 2: Integrate and verify classify folder structures conservatively</name>
<files>backend/handler/scan_folder_classification.py, backend/handler/filesystem/roms_handler.py</files>
<action>Document endpoint and traversal semantics in the module. Run a small isolated, read-only temporary-directory probe covering arbitrary folder names, direct ROMs, ambiguous mixed entries and each available existing grouping contract. Do not write tests or call providers. Update domain documentation affected by this plan in the same change. Record actual checks and any unexecuted cases in the wave report, including the Bausteine und Storybook section. After the story commit, the orchestrator runs ki-storybook-check for this wave before the next wave and commits its generated result with the wave report.</action>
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
Create `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-01-SUMMARY.md` after execution.
</output>
