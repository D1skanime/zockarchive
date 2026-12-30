---
phase: quick
plan: 261230-be4
status: complete
---

# Post-UAT Community behavior tests

Added direct tests of filter normalization and rejection, source-specific conflict identifiers, live authority and expired credentials, generation and projection checks, publisher ownership, idempotent confirmation and undo requests, stale preview rejection, rollback conflicts, generation changes, publication finalization, and semantic withdrawal of duplicate versus independent evidence. Frontend function and composable tests cover error mapping, filter identity and cursor navigation. No click, mouse, snapshot or provider calls are used. The tests use isolated mocks and do not access a persistent database.

The new backend file passed 21 cases with `--noconftest` and synthetic environment values; its existing directly related package-export file passed three cases in the initial targeted run. The frontend file passed nine cases, frontend typecheck passed and scoped Trunk passed. Two existing SQLAlchemy mapper warnings appeared. Full regression remains with ki-run. No product code changed; Storybook completion is a Team4S-only requirement and does not apply to this ZA job.
