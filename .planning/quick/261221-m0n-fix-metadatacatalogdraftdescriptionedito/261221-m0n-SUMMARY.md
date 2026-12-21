---
status: complete
---
# Quick Task 261221-m0n Summary

The catalog draft-description editor now exposes its i18n translator and the
description-editor refs directly to the Vue template. This restores template
ref unwrapping for the primitive disabled/loading/value props and resolves the
missing translator binding without changing runtime behavior or tests.

Verification: focused Trunk check and `npm run typecheck` passed. No tests or
test suites were added or run before Root UAT.
