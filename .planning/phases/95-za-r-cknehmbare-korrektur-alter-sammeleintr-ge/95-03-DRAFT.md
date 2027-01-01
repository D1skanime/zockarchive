---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "03"
type: execute
wave: 3
depends_on: ["95-02"]
files_modified: ["backend/endpoints/scan_corrections.py", "backend/endpoints/requests/scan_corrections.py", "backend/endpoints/responses/scan_corrections.py", "backend/handler/scan_correction_api.py", "docs/BACKEND_ARCHITECTURE.md"]
autonomous: true
requirements: ["Job 270101-ac35"]
must_haves:
  truths:
    - "Expose authorized correction lifecycle is observable and fails closed on uncertainty"
  artifacts:
    - path: "backend/endpoints/scan_corrections.py"
      provides: "Expose authorized correction lifecycle"
  key_links:
    - from: "backend/endpoints/scan_corrections.py"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "mapping-bound, reversible correction contract"
---

<objective>
Expose authorized correction lifecycle, implementing the locked decisions without using destructive legacy promotion.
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
<name>Task 1: Wire preview, confirmation, status and reversal</name>
<files>backend/endpoints/scan_corrections.py, backend/endpoints/requests/scan_corrections.py, backend/endpoints/responses/scan_corrections.py, backend/handler/scan_correction_api.py, docs/BACKEND_ARCHITECTURE.md</files>
<action>Register routes using existing scan endpoint and authorization patterns. Enforce server-side scan/admin permissions and mapping authorization on every operation, including status, resume and rollback. Preview returns parent, candidates, groups, existing matches, conflicts and opaque bound token; explicit confirmation consumes that exact token and stale evidence returns a re-preview conflict. Provide durable progress, retry, cancellation and reversal results without sensitive path leakage. Ensure concurrent duplicate requests resolve to the same operation and invalid requests cause no writes.</action>
<verify><automated>git diff --check</automated></verify>
<done>Wire preview, confirmation, status and reversal meets the action's specified behavior and fails closed where evidence is insufficient.</done>
</task>

<task type="auto">
<name>Task 2: Document and verify API contract</name>
<files>backend/endpoints/scan_corrections.py, backend/endpoints/requests/scan_corrections.py, backend/endpoints/responses/scan_corrections.py, backend/handler/scan_correction_api.py, docs/BACKEND_ARCHITECTURE.md</files>
<action>Update backend architecture with correction state machine, evidence scope, permissions, visibility and reversal limitations. Generate frontend types using existing backend-owned OpenAPI workflow where possible; record exact commands and limitations. Run a bounded isolated integration probe with two children and an existing child, stale revision, ambiguous overlap, multidisc, replay, interruption and rollback; use synthetic data only and no external provider. Record observed outcomes, not expectations.</action>
<verify><automated>git diff --check</automated></verify>
<done>Document and verify API contract meets the action's specified behavior and fails closed where evidence is insufficient.</done>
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
Record actual wave commit, commands, results, evidence, dependencies and unexecuted cases in WAVE-3-CHECKS.md. Include a Bausteine und Storybook section with component path, status, story title and reuse, or state why nothing is visible. Run relevant existing checks or a small isolated probe; do not add tests or run a full suite. After stories are committed and before the next wave run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 3, resolve missing stories and commit its generated file with the wave report. Human performs browser UAT. Report only observed evidence.
</verification>

<success_criteria>
The actions and locked decisions hold, domain documentation matches implementation, and actual wave evidence is recorded.
</success_criteria>

<output>
Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-03-SUMMARY.md after execution.
</output>
