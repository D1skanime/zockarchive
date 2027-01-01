---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "03"
type: execute
wave: 3
depends_on: ["95-02"]
files_modified: ["backend/handler/database/download_archive_sets_handler.py","backend/handler/database/download_transfer_session_lifecycle.py","backend/handler/database/download_manifest_creation.py","docs/BACKEND_ARCHITECTURE.md"]
autonomous: true
requirements: ["270101-ac35-FOUNDATION"]
must_haves:
  truths:
    - "The scoped catalog boundary is documented from observed behavior and remains fail-closed."
  artifacts:
    - path: "backend/handler/database/download_archive_sets_handler.py"
      provides: "Protect identified operational relation writers"
  key_links:
    - from: "backend/handler/database/download_archive_sets_handler.py"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "Phase 94 protection contract"
---
<objective>Protect identified operational relation writers. Preserve Phase 94 safety and provide honest evidence for the later correction.</objective>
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
<name>Task 1: Protect identified operational relation writers</name>
<files>backend/handler/database/download_archive_sets_handler.py, backend/handler/database/download_transfer_session_lifecycle.py, backend/handler/database/download_manifest_creation.py, docs/BACKEND_ARCHITECTURE.md</files>
<action>Trace archive-set replace versus create/import, resolve old and new ROM owners and actual outer callers before locks. Where a stable owner can be established, acquire the existing ROM fence before archive-set locks, then current-recheck the relation; reject changed or ambiguous owners and preserve transaction ownership. Do not infer ordering from a loaded ORM object.</action>
<verify><automated>python -m compileall -q backend/handler/database/download_archive_sets_handler.py backend/handler/database/download_transfer_session_lifecycle.py backend/handler/database/download_manifest_creation.py</automated></verify>
<done>Actual entry points and limitations are documented, and specified changes retain closed guards.</done>
</task>
<task type="auto">
<name>Task 2: Verify and document the boundary</name>
<files>backend/handler/database/download_archive_sets_handler.py, backend/handler/database/download_transfer_session_lifecycle.py, backend/handler/database/download_manifest_creation.py, docs/BACKEND_ARCHITECTURE.md, .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-BOUNDARIES.md</files>
<action>Trace transfer lifecycle/cleanup and manifest insertion from actual entry points to persisted owner and lock order. Apply the existing parent fence before dependent rows where ownership is stable and safe, with current revalidation and sorted old/new owners; fail closed on unresolved ownership without altering normal unrelated data. Document whether each relation can be safely included in future undo evidence, and include every correction-relevant caller and close any uncovered path before advancing. Probe actual changed entry points using populated isolated two-session data, contention, commit, rollback and changed-owner races; document all substitutions and untested cases.</action>
<verify><automated>python -m compileall -q backend/handler/database/download_archive_sets_handler.py backend/handler/database/download_transfer_session_lifecycle.py backend/handler/database/download_manifest_creation.py</automated></verify>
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
Run targeted existing checks or isolated synthetic probes on changed paths and their dependent flows; no new durable tests or full suites. Write WAVE-3-CHECKS.md with revision, exact commands, results, evidence, dependencies and unexecuted cases. Include "## Bausteine und Storybook" and "nichts Sichtbares: Backend-only" unless a visible component is changed. Run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 3 after wave commit and before the next wave; commit its generated result and the report. No browser UAT for this backend-only phase.
</verification>
<success_criteria>Changes are covered by observed checks, both guards remain closed, and unsupported paths are explicitly identified. Do not claim complete correction safety without evidence.</success_criteria>
<output>Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-03-SUMMARY.md after execution.</output>
