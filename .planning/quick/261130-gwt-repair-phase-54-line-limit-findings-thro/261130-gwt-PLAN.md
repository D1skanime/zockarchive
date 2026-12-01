---
type: quick
status: in_progress
---

# Repair Phase 54 line-limit findings

## Scope

Move the newly extracted, static TGDB and Hasheous platform tables into data
resources behind small typed loaders. Preserve the existing exported mappings
and handler imports. Record the pre-existing baseline-size findings without
claiming unrelated decomposition work.

## Steps

1. Convert the static enum-keyed platform tables to JSON resources and retain
   enum-keyed runtime mappings through typed loader modules.
2. Run scoped static checks and size checks for the changed modules only.
3. Record the correction and the retained baseline-size inventory.

## Verification

Confirm both exported mapping names retain their enum-keyed entries and that
the Python loader modules are within the configured limit. Do not run tests.
