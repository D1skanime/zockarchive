---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "05"
type: execute
wave: 5
depends_on: ["95-04"]
files_modified: ["backend/handler/database/catalog_visibility.py","backend/handler/database/catalog_rom_fence.py","backend/handler/scan_folder_conflicts.py"]
autonomous: true
requirements: ["270101-ac35-FOUNDATION"]
must_haves:
  truths:
    - "All correction-relevant paths in this boundary have observed protection."
  artifacts:
    - path: "backend/handler/database/catalog_visibility.py"
      provides: "Close discovered paths and verify full coverage"
  key_links:
    - from: "backend/handler/database/catalog_visibility.py"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "Phase 94 transaction and evidence contract"
---
<objective>Close discovered paths and verify full coverage, with completeness as an execution gate and both guards closed.</objective>
<execution_context>
@/home/d1sk/.codex/get-shit-done/workflows/execute-plan.md
@/home/d1sk/.codex/get-shit-done/templates/summary.md
</execution_context>
<context>
@.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md
@.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-PLANNING-INVENTORY.md
@.planning/phases/94-za-reversible-correction-of-misclassified-collection-entries/94-FOLLOWUP-CONTRACT.md
@.planning/phases/94-za-reversible-correction-of-misclassified-collection-entries/94-LOCK-CONTRACT.md
Read Phase 94 boundaries, verification, previous wave evidence and current Phase 95 wave reports. One fresh gsd-executor per plan. No tests added, no full suite, browser, real catalog, NAS, live external service or deployment. Use synthetic isolated probes. Follow code-size and domain-documentation rules. Stories for changed visible components are in the same task; none anticipated.
</context>
<tasks>
<task type="auto">
<name>Task 1: Close discovered paths and verify full coverage</name>
<files>backend/handler/database/catalog_visibility.py, backend/handler/database/catalog_rom_fence.py, backend/handler/scan_folder_conflicts.py</files>
<action>Cross-check reader, insert and writer matrices against all ORM models, direct SQL, route registrations, scheduled jobs and actual call graphs for the protected aggregate and affected children. Implement and probe every correction-relevant omitted entry point, including cached representations and owner-changing operations; expand file ownership and revise plans with independent review if new work exceeds this plan. Physical scan/recovery remains distinct from public visibility. Both guards remain unconditionally closed.</action>
<verify><automated>git diff --check</automated></verify>
<done>Each relevant path in this boundary is mapped and missing fences are addressed; no guard has been opened.</done>
</task>
<task type="auto">
<name>Task 2: Prove every relevant boundary</name>
<files>.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-WRITER-MATRIX.md, docs/BACKEND_ARCHITECTURE.md</files>
<action>For each entry record actual code, ownership and isolation contract, actual evidence revision and observable test result. Demonstrate that an unfenced insertion or competing writer cannot change protected evidence under the correction's fence; exercise actual public HTTP/auth and cache paths with isolated synthetic policy and data, preserving unrelated physical records. Inability to demonstrate a relevant path blocks completion, not a passed or excluded result. Update backend architecture with implemented responsibility and limitations.</action>
<verify><automated>git diff --check</automated></verify>
<done>All relevant paths have actual evidence or the phase remains incomplete; architecture matches code.</done>
</task>
</tasks>
<threat_model>
| Boundary | Threat | Mitigation |
| --- | --- | --- |
| Concurrent writers | Phantom, stale owner or changed membership | Sorted transaction-owned locks, current rechecks and isolated contention probes. |
| Public/physical catalog | Disclosure or incorrect suppression | Audit all entry points; keep guard closed. |
</threat_model>
<verification>Record actual revision, commands, results, evidence, dependencies and open cases in WAVE-5-CHECKS.md. Include "## Bausteine und Storybook" and "nichts Sichtbares: Backend-only". Run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 5 after wave commit and before next wave; commit generated result and report. Use targeted existing checks and synthetic isolated probes only.</verification>
<success_criteria>All correction-relevant paths have observed evidence; unsupported paths block completion. Both guards remain closed.</success_criteria>
<output>Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-05-SUMMARY.md after execution.</output>
