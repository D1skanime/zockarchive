---
id: 261208-mli
title: Repair localized product identity regression assertions
status: complete
---

# Repair localized product identity regression assertions

## Scope

Reconcile the accepted PDF manual localization additions with the existing
locale semantic-contract test, without changing product locale files or
weakening key, brand, interpolation, or normalized-content assertions.

## Steps

1. Confirm every supported locale added the same five accepted PDF manual
   keys and that no existing ROM key was removed.
2. Update only the explicit expected normalized ROM digests.
3. Run only `project-locales.test.ts`, record the focused result, and commit
   the test and planning artifacts.
