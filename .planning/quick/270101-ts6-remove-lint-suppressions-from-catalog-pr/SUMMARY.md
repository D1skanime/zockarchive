---
status: complete
---
# Test import initialization

Replaced two unused-import lint suppressions with explicit ordered module initialization via `import_module`. The existing auth-before-endpoint order and all test assertions remain intact; product code is unchanged.

The two affected endpoint files passed together: 12 tests, using `pytest --noconftest` with an isolated temporary base path. Scoped `trunk check --no-fix` passed for both files. No full suite was run; the central gate owns the remaining regression.
