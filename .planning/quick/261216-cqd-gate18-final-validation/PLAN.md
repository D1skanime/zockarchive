---
id: 261216-cqd
title: Gate18 final validation contracts
status: complete
---

# Gate18 final validation contracts

1. Read the blocked Vitest raw reports and distinguish report parsing from the
   suites' import-time failures.
2. Update only stale test fixtures and mocks to the accepted manifest, source
   evidence, and native handoff contracts.
3. Run the five blocked frontend files, the three failed backend files through
   the disposable MariaDB harness, and TypeScript checking.

## Acceptance criteria

- No production file changes.
- Tests retain their assertions and exercise the current public contracts.
- Targeted frontend, backend, and type checks pass.
