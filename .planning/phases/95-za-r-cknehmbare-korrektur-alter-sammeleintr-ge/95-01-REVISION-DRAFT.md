---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified: ["backend/handler/database/catalog_visibility.py","backend/handler/database/roms_query_results.py","backend/handler/database/roms_files_media.py","docs/BACKEND_ARCHITECTURE.md"]
autonomous: true
requirements: ["270101-ac35-FOUNDATION"]
must_haves:
  truths:
    - "The scoped catalog boundary is documented from observed behavior and remains fail-closed."
  artifacts:
    - path: "backend/handler/database/catalog_visibility.py"
      provides: "Audit and close identified reader boundaries"
  key_links:
    - from: "backend/handler/database/catalog_visibility.py"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "Phase 94 protection contract"
---
<objective>Audit and close identified reader boundaries. Preserve Phase 94 safety and provide honest evidence for the later correction.</objective>
<execution_context>
@/home/d1sk/.codex/get-shit-done/workflows/execute-plan.md
@/home/d1sk/.codex/get-shit-done/templates/summary.md
</execution_context>
<context>
@.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md
@.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-PLANNING-INVENTORY.md
@.planning/phases/94-za-reversible-correction-of-misclassified-collection-entries/94-FOLLOWUP-CONTRACT.md
@.planning/phases/94-za-reversible-correction-of-misclassified-collection-entries/94-LOCK-CONTRACT.md
Read the actual Phase 94 verification, boundaries and relevant wave and quick evidence. Read all earlier Phase 95 WAVE reports. Respect Phase 94 lock order and transaction ownership. Keep both coverage guards throwing and public predicate unrestricted. No correction, real data, NAS, deployment, browser, new permanent tests or full suite. Use only synthetic isolated data. Existing evidence remains valid within its stated limits. Every plan has a fresh gsd-executor. Stories belong in the same task and wave as visible changes; this backend-only phase has none anticipated. Observe repository 500-line decomposition and domain documentation rules.
</context>
<tasks>
<task type="auto">
<name>Task 1: Audit and close identified reader boundaries</name>
<files>backend/handler/database/catalog_visibility.py, backend/handler/database/roms_query_results.py, backend/handler/database/roms_files_media.py, docs/BACKEND_ARCHITECTURE.md</files>
<action>Inventory actual public routes and callers for ROM list, direct ID, search, collections, statistics, saves/states, media, manifest, transfers and play history; trace Redis and any other cached resources. Record each entry point, predicate or owner check, physical/internal caller, cache key/invalidation and existing Phase 94 evidence or specific open case in 95-READER-MATRIX.md. Explicitly distinguish physical scan and recovery reads. Do not represent an unchecked path as covered.</action>
<verify><automated>python -m compileall -q backend/handler/database/catalog_visibility.py backend/handler/database/roms_query_results.py backend/handler/database/roms_files_media.py</automated></verify>
<done>Actual entry points and limitations are documented, and specified changes retain closed guards.</done>
</task>
<task type="auto">
<name>Task 2: Verify and document the boundary</name>
<files>backend/handler/database/catalog_visibility.py, backend/handler/database/roms_query_results.py, backend/handler/database/roms_files_media.py, docs/BACKEND_ARCHITECTURE.md, .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-BOUNDARIES.md</files>
<action>Repair confirmed gaps in the listed visibility and cache files only where behavior is well established: preserve unrestricted behavior while the guard is closed, bypass stale caches when a synthetic restricted policy applies, and ensure public readers honor the policy without changing physical reads. If another route needs changes, include its exact file in the inventory and change it in this wave; do not advance until all relevant public and cache routes are covered or the plan is formally revised and reviewed. Update backend architecture to describe actual public/physical and cache boundary.</action>
<verify><automated>python -m compileall -q backend/handler/database/catalog_visibility.py backend/handler/database/roms_query_results.py backend/handler/database/roms_files_media.py</automated></verify>
<done>Observed evidence and remaining unsupported cases are recorded without implying correction is enabled.</done>
</task>
</tasks>
<threat_model>
| Boundary | Threat | Disposition |
| --- | --- | --- |
| Public to physical catalog | Hidden record leaks through alternate read or cache | Audit actual paths; keep suppression guard closed and record missing coverage. |
| Concurrent writers to evidence | Stale snapshot, phantom or lock inversion | Maintain transaction-owned ordered locks, current rereads and reject unsupported cases. |
| Database to filesystem | Cross-host mutation or crash | No real filesystem writes; document lack of atomicity. |
</threat_model>
<verification>
Run targeted existing checks or isolated synthetic probes on changed paths and their dependent flows; no new durable tests or full suites. Write WAVE-1-CHECKS.md with revision, exact commands, results, evidence, dependencies and unexecuted cases. Include "## Bausteine und Storybook" and "nichts Sichtbares: Backend-only" unless a visible component is changed. Run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 1 after wave commit and before the next wave; commit its generated result and the report. No browser UAT for this backend-only phase.
</verification>
<success_criteria>Changes are covered by observed checks, both guards remain closed, and unsupported paths are explicitly identified. Do not claim complete correction safety without evidence.</success_criteria>
<output>Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-01-SUMMARY.md after execution.</output>
