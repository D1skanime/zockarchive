---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "04"
type: execute
wave: 4
depends_on: ["95-03"]
files_modified: ["frontend/src/v2/components/Scan/FolderCorrection.vue", "frontend/src/v2/components/Scan/FolderCorrection.stories.ts", "frontend/src/v2/components/Scan/FolderCorrectionActions.vue", "frontend/src/v2/components/Scan/FolderCorrectionActions.stories.ts"]
autonomous: true
requirements: ["Job 270101-ac35"]
must_haves:
  truths:
    - "Build correction review components is observable and fails closed on uncertainty"
  artifacts:
    - path: "frontend/src/v2/components/Scan/FolderCorrection.vue"
      provides: "Build correction review components"
  key_links:
    - from: "frontend/src/v2/components/Scan/FolderCorrection.vue"
      to: ".planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-CONTEXT.md"
      via: "mapping-bound, reversible correction contract"
---

<objective>
Build correction review components, implementing the locked decisions without using destructive legacy promotion.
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
<name>Task 1: Build review and explicit confirmation</name>
<files>frontend/src/v2/components/Scan/FolderCorrection.vue, frontend/src/v2/components/Scan/FolderCorrection.stories.ts, frontend/src/v2/components/Scan/FolderCorrectionActions.vue, frontend/src/v2/components/Scan/FolderCorrectionActions.stories.ts</files>
<action>Search existing lib, shared and Scan components and stories first; reuse their design primitives and protected review patterns. Render actual parent, child groups, existing entries, ambiguity, current evidence, explicit confirmation, pending/error states and destructive reversal confirmation. No game data is silently moved. Handle keyboard, mobile and localization; add corresponding translations following i18n rules. Per D-05 create stories in this same task for every new or changed visible component showing normal, empty, long/many and error synthetic states.</action>
<verify><automated>git diff --check</automated></verify>
<done>Build review and explicit confirmation meets the action's specified behavior and fails closed where evidence is insufficient.</done>
</task>

<task type="auto">
<name>Task 2: Build recovery and result controls</name>
<files>frontend/src/v2/components/Scan/FolderCorrection.vue, frontend/src/v2/components/Scan/FolderCorrection.stories.ts, frontend/src/v2/components/Scan/FolderCorrectionActions.vue, frontend/src/v2/components/Scan/FolderCorrectionActions.stories.ts</files>
<action>Display operation status, individual results, cancellation/resume where supported, stale-preview refresh and guarded reversal conflicts. Do not imply completion before server confirmation. Add stories in this plan for all changed visible components and update frontend component documentation. Identify all callers of any modified shared component and preserve their appearance unless explicitly intended.</action>
<verify><automated>git diff --check</automated></verify>
<done>Build recovery and result controls meets the action's specified behavior and fails closed where evidence is insufficient.</done>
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
Record actual wave commit, commands, results, evidence, dependencies and unexecuted cases in WAVE-4-CHECKS.md. Include a Bausteine und Storybook section with component path, status, story title and reuse, or state why nothing is visible. Run relevant existing checks or a small isolated probe; do not add tests or run a full suite. After stories are committed and before the next wave run $KI_HOME/bin/ki-storybook-check za --base main --job 270101-ac35 --wave 4, resolve missing stories and commit its generated file with the wave report. Human performs browser UAT. Report only observed evidence.
</verification>

<success_criteria>
The actions and locked decisions hold, domain documentation matches implementation, and actual wave evidence is recorded.
</success_criteria>

<output>
Create .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-04-SUMMARY.md after execution.
</output>
