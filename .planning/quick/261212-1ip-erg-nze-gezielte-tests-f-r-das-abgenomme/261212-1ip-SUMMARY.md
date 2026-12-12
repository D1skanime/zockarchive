---
quick_id: 261212-1ip
status: complete
date: 2026-12-12
---

# Direct post-UAT learning contracts

## Result

Added focused direct tests for the Phase 72 behavior accepted in live UAT.
The backend contracts cover a positive-only learned spelling suggestion, open
outcomes for explicit base-game and unrelated inputs, and exact provider-ID
validation including an invalid returned ID. Existing direct retraction tests
continue to cover withdrawal and endpoint authorization behavior.

The frontend helper contract now verifies localized keys for independent
confirmed contexts, positive evidence, and insufficient examples. Unknown
stored codes remain filtered rather than becoming an invisible assertion.

## Verification

- `python3 backend/tools/phase34.py backend --timeout 180 tests/handler/metadata/test_learning_repository.py`: 11 passed in a disposable isolated harness; cleanup reports no remaining resources and an unchanged source snapshot.
- `npx vitest run src/v2/components/MatchRom/types.test.ts`: 15 passed.
- Focused `trunk fmt`, `trunk check`, and `git diff --check`: passed.

No product code, browser automation, test server, full suite, external
provider request, or UAT fixture was used.
