---
status: in_progress
type: quick
task: "Repair Phase 89 regression test seams without weakening lock coverage"
---

# Scan fence regression repair

## Scope

Retarget the cross-process scan-read test at the actual fence import boundary
after the decorator's lazy import. Remove unnecessary lint suppressions from
the accepted Phase 89 direct-contract test by using the backend tools package.

## Acceptance

- The cross-process test still observes domain acquisition before the real
  scan-write fence.
- The Phase 89 test imports without lint suppressions.
- Run only these two affected test files and their scoped static checks.
