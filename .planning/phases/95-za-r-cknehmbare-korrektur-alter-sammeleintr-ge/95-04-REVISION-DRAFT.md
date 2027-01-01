---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "04"
type: execute
wave: 4
depends_on: ["95-03"]
files_modified: ["backend/handler/database/collections_handler.py","backend/handler/database/roms_mutations.py","backend/handler/database/roms_files_sync.py","backend/handler/database/screenshots_handler.py","backend/handler/database/saves_handler.py","backend/handler/database/states_handler.py"]
autonomous: true
requirements: ["270101-ac35-FOUNDATION"]
must_haves:
  truths:
    - "All correction-relevant paths in this boundary have observed protection."
  artifacts:
    - path: "backend/handler/database/collections_handler.py"
      provides: "Complete relation writer and cascade coverage"
  key_links:
    - from: "backend/handler/database/collections_handler.py"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "Phase 94 transaction and evidence contract"
---
<objective>Complete relation writer and cascade coverage, with completeness as an execution gate and both guards closed.</objective>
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
<name>Task 1: Complete relation writer and cascade coverage</name>
<files>backend/handler/database/collections_handler.py, backend/handler/database/roms_mutations.py, backend/handler/database/roms_files_sync.py, backend/handler/database/screenshots_handler.py, backend/handler/database/saves_handler.py, backend/handler/database/states_handler.py</files>
<action>Inventory every mutation and caller affecting the ROM-owned tables enumerated in 94-BOUNDARIES.md, including collection bulk changes and user cascades, sibling endpoints, files, tracks, notes, components, owned media, save/state/screenshot, history, backup and jobs. Map each to outer transaction, old/new owner, lock order, current recheck and existing exact evidence. Cover inserts, updates, deletes and reassignment, including nullable and indirect owner chains. Correct missing coordination at actual outer boundaries; acquire all owners sorted after platform/root scope, reject changing membership and unsafe caller sessions, preserve transaction ownership and do not force autoflush.</action>
<verify><automated>git diff --check</automated></verify>
<done>Each relevant path in this boundary is mapped and missing fences are addressed; no guard has been opened.</done>
</task>
<task type="auto">
<name>Task 2: Prove every relevant boundary</name>
<files>.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-WRITER-MATRIX.md, docs/BACKEND_ARCHITECTURE.md</files>
<action>Run populated isolated two-session probes of every newly covered real entry family and dependent cascades: hold each old and new owner, contention, commit and rollback, concurrent owner change and missing-child insertion. Reuse valid Phase 94 evidence only for the cases it actually demonstrates. Record per-path coverage and remaining cases in 95-WRITER-MATRIX.md. Any correction-relevant unresolved writer blocks the next wave.</action>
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
<verification>Record actual revision, commands, results, evidence, dependencies and open cases in WAVE-4-CHECKS.md. Include "## Bausteine und Storybook" and "nichts Sichtbares: Backend-only". Run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 4 after wave commit and before next wave; commit generated result and report. Use targeted existing checks and synthetic isolated probes only.</verification>
<success_criteria>All correction-relevant paths have observed evidence; unsupported paths block completion. Both guards remain closed.</success_criteria>
<output>Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-04-SUMMARY.md after execution.</output>
