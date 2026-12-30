---
phase: 93
plan: "08"
type: execute
wave: 6
depends_on: ["93-07"]
files_modified: ["frontend/src/v2/components/Scan/ScanViewContent.vue","frontend/src/v2/views/Scan.vue","frontend/src/v2/views/Scan.stories.ts","docs/BACKEND_ARCHITECTURE.md","docs/FRONTEND_ARCHITECTURE.md",".planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-UAT-HANDOFF.md"]
autonomous: true
requirements: ["Job 261230-4d35, approved first-scope split"]
must_haves:
  truths:
    - "Document and verify the phase"
  artifacts:
    - path: "docs/BACKEND_ARCHITECTURE.md"
      provides: "Document and verify the phase"
  key_links:
    - from: "docs/BACKEND_ARCHITECTURE.md"
      to: "backend/handler/scan_collection_discovery.py"
      via: "existing mapping-bound scan contract"
---

<objective>
Document and verify the phase. Deliver only the approved hierarchical detection scope.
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
<name>Task 1: Document and verify the phase</name>
<files>docs/BACKEND_ARCHITECTURE.md, docs/FRONTEND_ARCHITECTURE.md, docs, .planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-UAT-HANDOFF.md</files>
<action>Follow 93-UI-SPEC.md and integrate the completed review component into the actual Scan view and its existing protected flow. Add or update stories for every visible changed composite, including ScanViewContent, and the whole actual Scan view story under Im Einsatz with desktop, tablet and mobile states using synthetic data and mocked auth. Update affected architecture and operational documentation for mapping ownership, classification, incremental completeness, decisions, correction/rollback, permission boundaries and scan/review UI. Include resource budgets, known measured limitations, the separate contextual-learning follow-up and future large-scale comparison strategy. Review size policy and extract responsibilities where needed; do not modify historical Phase 92. In ScanViewContent use selected platform mapping to initialize useScanFolderReview, pass its state to FolderStructureReview and wire every emitted action to its corresponding composable function. Feed selected full relative path into useScanView.scanSubfolder and the existing filesystem_scope_paths request contract; preserve PcSubfolderScanDialog's distinct collectionPromotion behavior. Surface loading, partial, stale and permission errors, and keep correction preview and confirm as distinct user actions. Add a ScanViewContent story alongside its change and an actual Scan.vue Im Einsatz story.</action>
<verify><automated>git diff --check; python -m compileall -q backend/handler backend/models backend/endpoints</automated></verify>
<done>The described contract is implemented conservatively, with bounded authority and no private data export.</done>
</task>

<task type="auto">
<name>Task 2: Integrate and verify document and verify the phase</name>
<files>docs/BACKEND_ARCHITECTURE.md, docs/FRONTEND_ARCHITECTURE.md, docs, .planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-UAT-HANDOFF.md</files>
<action>Run appropriate scoped lint, backend compilation, frontend typecheck and build, existing targeted affected checks only, and consolidate earlier wave evidence without rerunning valid cases. Document precise human Dev UAT: read-only real GB root, bounded selected samples with free/nested names and direct files, independent multidisc platform, ambiguous confirmation/reuse/revoke, safe old-entry correction and rollback if available, region distinction and unchanged NAS. No full scan or release. Update domain documentation affected by this plan in the same change. Record actual checks and any unexecuted cases in the wave report, including the Bausteine und Storybook section. After the story commit, the orchestrator runs ki-storybook-check for this wave before the next wave and commits its generated result with the wave report.</action>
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
At each wave end record commit, commands, result, dependencies, open cases and story inventory in WAVE-6-CHECKS.md. Run existing directly relevant checks or small isolated probes, never a full suite or new tests. The orchestrator executes the mandatory story counter for the wave and resolves missing stories before continuing. Human performs browser and Dev NAS UAT.
</verification>

<success_criteria>
The objective and task done criteria hold; no evidence is claimed without execution.
</success_criteria>

<output>
Create `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-08-SUMMARY.md` after execution.
</output>
