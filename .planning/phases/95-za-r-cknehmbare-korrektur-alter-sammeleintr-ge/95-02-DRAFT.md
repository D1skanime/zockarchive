---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "02"
type: execute
wave: 2
depends_on: ["95-01"]
files_modified: ["backend/handler/scan_correction_execution.py", "backend/handler/scan_correction_reversal.py", "backend/handler/database/catalog_correction_visibility.py", "backend/handler/database/roms_query_filters.py", "backend/handler/scan_folder_conflicts.py"]
autonomous: true
requirements: ["Job 270101-ac35"]
must_haves:
  truths:
    - "Execute and reverse corrections safely is observable and fails closed on uncertainty"
  artifacts:
    - path: "backend/handler/scan_correction_execution.py"
      provides: "Execute and reverse corrections safely"
  key_links:
    - from: "backend/handler/scan_correction_execution.py"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "mapping-bound, reversible correction contract"
---

<objective>
Execute and reverse corrections safely, implementing the locked decisions without using destructive legacy promotion.
</objective>

<execution_context>
@/home/d1sk/.codex/get-shit-done/workflows/execute-plan.md
@/home/d1sk/.codex/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md
@.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb/93-CONTEXT.md
@CLAUDE.md
@AGENTS.md

Read 94-VERIFICATION.md, 94-FOLLOWUP-CONTRACT.md, 94-LOCK-CONTRACT.md, 94-BOUNDARIES.md and earlier WAVE-*-CHECKS.md and relevant repository skills before editing. Each plan uses a fresh gsd-executor. No new tests before human UAT, no full suite, browser, live provider, real catalog mutation, NAS write or deployment. Stories for each visible component belong in the same task and wave; the actual view gets an Im Einsatz story in its composition wave. Search existing primitives first. Follow the 500-line decomposition review and domain documentation rules.
</context>

<tasks>
<task type="auto">
<name>Task 1: Implement atomic publication and recovery</name>
<files>backend/handler/scan_correction_execution.py, backend/handler/scan_correction_reversal.py, backend/handler/database/catalog_correction_visibility.py, backend/handler/database/roms_query_filters.py, backend/handler/scan_folder_conflicts.py</files>
<action>Under existing write fences and database locks revalidate preview, mapping, fresh source evidence, parent and complete catalog/relationship evidence immediately before mutation. Reuse exact individual entries and existing grouped candidates; create only uniquely identified missing entries with durable per-item identity and revision evidence. Retain the parent and its relationships and assets untouched, expose correction-specific suppression through all catalog list, direct access, search, statistics and scan reconciliation boundaries. Implement and prove each relevant real reader and writer identified in 95-BOUNDARIES.md before invoking either guard. Cover real routes, caches, inserts and supported PostgreSQL, MariaDB and MySQL isolation with isolated populated two-session probes including earlier snapshots, contention, rollback and restart; unsupported paths and versions fail closed. Use current locking reads and Phase 94 lock ordering. Never call destructive promotion or transfer data based on folder names. Per D-02 and D-03 make each committed step recoverable and idempotent after restart, partial failure and repeated requests.</action>
<verify><automated>git diff --check</automated></verify>
<done>Implement atomic publication and recovery meets the action's specified behavior and fails closed where evidence is insufficient.</done>
</task>

<task type="auto">
<name>Task 2: Implement guarded reversal</name>
<files>backend/handler/scan_correction_execution.py, backend/handler/scan_correction_reversal.py, backend/handler/database/catalog_correction_visibility.py, backend/handler/database/roms_query_filters.py, backend/handler/scan_folder_conflicts.py</files>
<action>Lock the operation and all relevant rows, compare complete fingerprints including related records and later user data, and atomically restore parent visibility. Remove only correction-created children demonstrably unchanged and without later associated data, using an appropriate lifecycle that does not delete original media or source files. Preserve pre-existing children. On any uncertainty or later change report conflict without mutation; repeated reversal returns the same result. Explicitly handle cancellation and recovery at each durable state and document transactional boundaries.</action>
<verify><automated>git diff --check</automated></verify>
<done>Implement guarded reversal meets the action's specified behavior and fails closed where evidence is insufficient.</done>
</task>
</tasks>

<threat_model>
| Boundary | Threat | Disposition |
|---|---|---|
| Client to API | Unauthorized or replayed mutation | Enforce permissions, revision-bound confirmation and idempotency. |
| Inventory to catalog | Stale or ambiguous identity | Revalidate bounded source and catalog evidence; fail closed. |
| Reversal to later changes | Data loss | Lock and compare complete evidence; preserve later data and report conflicts. |
| Mapping to filesystem | Escape or write to source | Reuse mapping-bound read context; never write NAS. |
</threat_model>

<verification>
Record actual wave commit, commands, results, evidence, dependencies and unexecuted cases in WAVE-2-CHECKS.md. Include a Bausteine und Storybook section with component path, status, story title and reuse, or state why nothing is visible. Run relevant existing checks or a small isolated probe; do not add tests or run a full suite. After stories are committed and before the next wave run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 2, resolve missing stories and commit its generated file with the wave report. Human performs browser UAT. Report only observed evidence.
</verification>

<success_criteria>
The actions and locked decisions hold, domain documentation matches implementation, and actual wave evidence is recorded.
</success_criteria>

<output>
Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-02-SUMMARY.md after execution.
</output>
