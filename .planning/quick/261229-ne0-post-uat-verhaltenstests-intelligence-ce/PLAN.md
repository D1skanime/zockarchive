---
phase: 91
quick: 261229-ne0
status: in_progress
---
# Post-UAT intelligence behavior tests

1. Exercise queue selection, filtering, stale responses, match feedback, bulk selection, preview, confirmation and failures through the composable without UI events.
2. Exercise backend review contracts, bounded facts and scoped selection guards directly, including failures and recovery. Use existing isolated fixtures only.
3. Run the new and directly affected test files, targeted lint and typecheck, then record the result and commit. No Storybook work applies to ZA.
