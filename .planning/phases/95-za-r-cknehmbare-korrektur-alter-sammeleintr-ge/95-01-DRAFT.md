---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified: ["backend/models/scan_correction.py", "backend/handler/scan_correction_preview.py", "backend/handler/scan_correction_evidence.py", "backend/alembic/versions"]
autonomous: true
requirements: ["Job 270101-ac35"]
must_haves:
  truths:
    - "Persist revision-bound correction previews is observable and fails closed on uncertainty"
  artifacts:
    - path: "backend/models/scan_correction.py"
      provides: "Persist revision-bound correction previews"
  key_links:
    - from: "backend/models/scan_correction.py"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "mapping-bound, reversible correction contract"
---

<objective>
Persist revision-bound correction previews, implementing the locked decisions without using destructive legacy promotion.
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
<name>Task 1: Define durable correction and evidence contracts</name>
<files>backend/models/scan_correction.py, backend/handler/scan_correction_preview.py, backend/handler/scan_correction_evidence.py, backend/alembic/versions</files>
<action>First inventory actual affected reader, writer, ownership, lock order, missing-row insert, session and dialect boundaries against the Phase 94 contracts; record outstanding evidence in 95-BOUNDARIES.md and retain both guards closed. Add migration using the repository's actual Alembic location and a bounded persistent operation with unique idempotency key, actor, mapping binding/revision, inventory run/generation, source subtree digest, parent incarnation, complete catalog evidence and item outcomes. Capture exact revision evidence for parent and all related user, media and association rows, not just Rom.updated_at. Lock and compare evidence under the write transaction. Define states previewed, executing, completed, reverting, reverted and conflict, with durable checkpoints. Enforce unique active operation for overlapping parent and source identity. Per D-01 through D-03, fail closed on missing or bounded-out evidence and keep data local.</action>
<verify><automated>git diff --check</automated></verify>
<done>Define durable correction and evidence contracts meets the action's specified behavior and fails closed where evidence is insufficient.</done>
</task>

<task type="auto">
<name>Task 2: Implement conservative preview</name>
<files>backend/models/scan_correction.py, backend/handler/scan_correction_preview.py, backend/handler/scan_correction_evidence.py, backend/alembic/versions</files>
<action>Use MappingReadContext and complete current FolderInventoryRun/Work, source and candidate identities and inspect_folder_conflicts to classify parent and grouped children. Produce exact existing matches, safely new children and explicit unresolved overlaps, including multidisc groups; never infer identity from names. Account for the parent overlap deliberately without bypassing other owners. Revalidate actual source subtree and catalog state, not merely cached inventory generation. Bound traversal and return incomplete/conflict on uncertainty. Preserve all parent relations and document exact snapshot coverage and limits.</action>
<verify><automated>git diff --check</automated></verify>
<done>Implement conservative preview meets the action's specified behavior and fails closed where evidence is insufficient.</done>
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
Record actual wave commit, commands, results, evidence, dependencies and unexecuted cases in WAVE-1-CHECKS.md. Include a Bausteine und Storybook section with component path, status, story title and reuse, or state why nothing is visible. Run relevant existing checks or a small isolated probe; do not add tests or run a full suite. After stories are committed and before the next wave run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 1, resolve missing stories and commit its generated file with the wave report. Human performs browser UAT. Report only observed evidence.
</verification>

<success_criteria>
The actions and locked decisions hold, domain documentation matches implementation, and actual wave evidence is recorded.
</success_criteria>

<output>
Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-01-SUMMARY.md after execution.
</output>
