# Phase 93 source coverage

**Status: BLOCKED, draft plans are not executable.** Independent review identified unbounded correction scope and an unresolved freshness contract. Plan 05 lacks a complete persistent correction and recovery model and all direct read and mutation boundaries. Plan 06 is concurrently scheduled despite needing the correction contract. Plan 03 proposes checking every directory but the accepted requirement asks reuse without full reinventory; the available reliable change-feed contract is not established. A later plan must specify bounded persistence, resource budgets and a sound invalidation proof without claiming directory metadata alone proves descendant freshness. The existing plan coverage table describes intent, not a validated solution.

Recommended owner decision: separate hierarchical detection and review, reversible existing-entry correction, and contextual learning into successive assignments. The first scope must still settle the freshness requirement explicitly; absent a trustworthy change journal, state the tradeoff instead of asserting a no-reinventory guarantee.

| Source | Item | Plan |
|---|---|---|
| Goal | Content classification and grouping protections | 01 |
| Goal | Mapping-scoped confirmed choices and revocation | 02, 06, 07 |
| Goal | Safe bounded hierarchy, continuation and incomplete inventory | 03, 04 |
| Goal | Shared scan, preview, scope, count and distinct path identities | 04 |
| Goal | Reversible correction with retained data and conflict guards | 05, 07 |
| Goal | Review UI and documented human acceptance | 06, 07, 08 |
| Requirement | Approved first-scope split, job 261230-4d35 | 01-08 |
| Context | Authority boundary, read-only source and no folder-only region | 01-06 |
| Context | Unchanged choices and subtrees reused; changes reconsidered | 02-04 |
| Context | Story per component and actual page, ordered by wave | 07, 08 |
| Context | Existing focused checks, no new pre-UAT tests or full suite | 01-08 |
| Context | Architecture, budgets, limitations and UAT | 08; affected plans |
| Research | Existing policy, safe access, grouping and evidence contracts | 01-04, 06 |
| Research | Promotion audit is not undo; restore user relations with conflicts and limits | 05 |
| Research | No cached-root freshness assumption; missing reconciliation blocked on incomplete scope | 03, 04 |
| Research | Existing selection entry point and generated contracts; UI story | 06-08 |

Context-derived learning transfer, Intelligence Center changes, trained-model work and comparative evaluation are excluded by the approved phase split. Follow-up planning must begin from accepted detection rather than claiming those capabilities in this phase.
