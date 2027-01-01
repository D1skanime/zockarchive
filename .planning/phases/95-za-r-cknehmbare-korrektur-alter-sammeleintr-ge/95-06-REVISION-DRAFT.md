---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "06"
type: execute
wave: 6
depends_on: ["95-05"]
files_modified: ["docs/BACKEND_ARCHITECTURE.md"]
autonomous: true
requirements: ["270101-ac35-FOUNDATION"]
must_haves:
  truths:
    - "The scoped catalog boundary is documented from observed behavior and remains fail-closed."
  artifacts:
    - path: "docs/BACKEND_ARCHITECTURE.md"
      provides: "Demonstrate database limits and hand off contracts"
  key_links:
    - from: "docs/BACKEND_ARCHITECTURE.md"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "Phase 94 protection contract"
---
<objective>Demonstrate database limits and hand off contracts. Preserve Phase 94 safety and provide honest evidence for the later correction.</objective>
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
<name>Task 1: Demonstrate database limits and hand off contracts</name>
<files>docs/BACKEND_ARCHITECTURE.md</files>
<action>Build an evidence matrix from the earlier wave reports and Phase 94's existing results for each actual participating reader, writer, insert path and supported database. Probe only open or invalidated cases against isolated populated PostgreSQL, MariaDB and MySQL where available: clean READ COMMITTED, prior repeatable-read snapshot, sorted locks, missing-row insert contention, transaction owner, rollback and retry. Record exact engine versions, actual entry points, commands, substitutions and outcomes; unavailable or unproved required paths and dialects block phase completion, not passed. Do not repeat valid Phase 94 cases.</action>
<verify><automated>git diff --check</automated></verify>
<done>Actual entry points and limitations are documented, and specified changes retain closed guards.</done>
</task>
<task type="auto">
<name>Task 2: Verify and document the boundary</name>
<files>docs/BACKEND_ARCHITECTURE.md, .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-BOUNDARIES.md</files>
<action>Create 95-FOLLOWUP-CONTRACT.md for assignments 2 and 3, identifying verified source/mapping, reader, writer, insert, isolation and lock boundaries, closed guards, direct SQL and external filesystem limitations and all remaining work needed before activation. Update backend architecture to match the implemented behavior. Check that no existing aggregate, source file, user relation or deployment was modified and no preview, lifecycle, API or UI was implemented. The phase cannot complete until every correction-relevant path has actual proof; both guards nevertheless remain closed for the later assignment.</action>
<verify><automated>git diff --check</automated></verify>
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
Run targeted existing checks or isolated synthetic probes on changed paths and their dependent flows; no new durable tests or full suites. Write WAVE-6-CHECKS.md with revision, exact commands, results, evidence, dependencies and unexecuted cases. Include "## Bausteine und Storybook" and "nichts Sichtbares: Backend-only" unless a visible component is changed. Run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 6 after wave commit and before the next wave; commit its generated result and the report. No browser UAT for this backend-only phase.
</verification>
<success_criteria>Changes are covered by observed checks, both guards remain closed, and unsupported paths are explicitly identified. Do not claim complete correction safety without evidence.</success_criteria>
<output>Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-06-SUMMARY.md after execution.</output>
