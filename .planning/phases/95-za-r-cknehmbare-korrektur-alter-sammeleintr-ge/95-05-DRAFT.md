---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "05"
type: execute
wave: 5
depends_on: ["95-04"]
files_modified: ["frontend/src/v2/views/Scan.vue", "frontend/src/v2/views/Scan.stories.ts", "frontend/src/v2/components/Scan/ScanViewContent.vue", "frontend/src/v2/components/Scan/ScanViewContent.stories.ts", "frontend/src/v2/stores/scanCorrection.ts", "docs/FRONTEND_ARCHITECTURE.md"]
autonomous: true
requirements: ["Job 270101-ac35"]
must_haves:
  truths:
    - "Integrate correction into scan workflow is observable and fails closed on uncertainty"
  artifacts:
    - path: "frontend/src/v2/views/Scan.vue"
      provides: "Integrate correction into scan workflow"
  key_links:
    - from: "frontend/src/v2/views/Scan.vue"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "mapping-bound, reversible correction contract"
---

<objective>
Integrate correction into scan workflow, implementing the locked decisions without using destructive legacy promotion.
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
<name>Task 1: Wire accessible end-to-end workflow</name>
<files>frontend/src/v2/views/Scan.vue, frontend/src/v2/views/Scan.stories.ts, frontend/src/v2/components/Scan/ScanViewContent.vue, frontend/src/v2/components/Scan/ScanViewContent.stories.ts, frontend/src/v2/stores/scanCorrection.ts, docs/FRONTEND_ARCHITECTURE.md</files>
<action>Integrate entry from existing protected scan conflict workflow, mapping and catalog selection, preview, explicit confirmation, progress, safe resume and reversal. Use generated API types and existing permissions and loading/error patterns; no direct NAS mutation or provider calls. Update stories for every modified visible component and the real Scan view under Im Einsatz, with synthetic desktop, tablet and mobile states, including conflict and reversal.</action>
<verify><automated>git diff --check</automated></verify>
<done>Wire accessible end-to-end workflow meets the action's specified behavior and fails closed where evidence is insufficient.</done>
</task>

<task type="auto">
<name>Task 2: Complete documentation and technical handoff</name>
<files>frontend/src/v2/views/Scan.vue, frontend/src/v2/views/Scan.stories.ts, frontend/src/v2/components/Scan/ScanViewContent.vue, frontend/src/v2/components/Scan/ScanViewContent.stories.ts, frontend/src/v2/stores/scanCorrection.ts, docs/FRONTEND_ARCHITECTURE.md</files>
<action>Update frontend architecture and user workflow with permissions, changed shared-component usage and limitations. Run frontend typecheck, lint and build, backend compilation and bounded isolated integration checks at actual commits; never run full suites or add tests. Commit the usable flow and request the mandatory human Wave UAT on a small isolated dev dataset; await its outcome before further waves. Document concrete human UAT for isolated GB parent, two children with one existing child, no duplicate, retained associations/media, stale preview, ambiguity, multidisc and rollback. No actual user catalog changes.</action>
<verify><automated>git diff --check</automated></verify>
<done>Complete documentation and technical handoff meets the action's specified behavior and fails closed where evidence is insufficient.</done>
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
Record actual wave commit, commands, results, evidence, dependencies and unexecuted cases in WAVE-5-CHECKS.md. Include a Bausteine und Storybook section with component path, status, story title and reuse, or state why nothing is visible. Run relevant existing checks or a small isolated probe; do not add tests or run a full suite. After stories are committed and before the next wave run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 5, resolve missing stories and commit its generated file with the wave report. Human performs browser UAT. Report only observed evidence.
</verification>

<success_criteria>
The actions and locked decisions hold, domain documentation matches implementation, and actual wave evidence is recorded.
</success_criteria>

<output>
Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-05-SUMMARY.md after execution.
</output>
