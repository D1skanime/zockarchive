---
quick_id: 261227-bb3c
status: complete
---

# Accepted Phase 88 evaluation behavior tests

Added direct tests for label exclusion and exact-versus-transfer metrics,
identity-family split rejection, and the disposable offline command output.
The focused test uses `--noconftest` because the tool has no application,
database or container dependency and the repository-wide conftest correctly
refuses an unprovisioned Phase-34 database target.

Verification: `cd backend && uv run pytest --noconftest
tests/tools/test_phase88_learning_evaluation.py -q` passed, 3 tests. Scoped
Trunk and `git diff --check` passed.
