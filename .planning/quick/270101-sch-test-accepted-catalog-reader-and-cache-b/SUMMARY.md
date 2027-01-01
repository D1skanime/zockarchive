---
status: complete
---
# Accepted reader and cache regression tests

Added focused direct tests for music tracks and four facets, virtual collection membership and cache bypass; activity projection, socket invalidation and frontend refresh; netplay visibility; sync and streaming projections; and manifest access. Tests exercise ordinary and synthetic restricted policies, ownership and missing or hidden records as appropriate. No production code was changed.

## Results

- Four endpoint test files: 18 passed together with `pytest --noconftest`; each activity and netplay file also passed independently. Synthetic base path and local stubs were used. Two SQLAlchemy relationship warnings were emitted.
- `test_catalog_reader_visibility_isolated.py`: 3 passed with `pytest --confcutdir=backend/tests/handler/database`, synthetic configuration and in-memory SQLite; two SQLAlchemy relationship warnings. The project's standard database harness was not used.
- `npm run test -- src/stores/activity.test.ts`: 3 passed.
- `trunk check --no-fix` passed for the six new test files. Formatting was applied to the three relevant files before the final checks.

The initial combined endpoint collection exposed an import-order dependency in the test setup; the test files were corrected and the combined targeted run passed. These tests use fakes or reduced SQLite schemas; they do not prove real Redis, full migrations, supported database dialects or concurrency. The central gate owns the complete regression run. No full suite, external service, real inventory or browser was used.
