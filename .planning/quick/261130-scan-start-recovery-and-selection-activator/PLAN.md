---
status: in_progress
job_id: 261129-008b
kind: uat-fix
---

# Restore scan start recovery and selection activation

## Evidence

The read-only pgdp-dev inspection found active operation
`85c425eb-45f4-41d7-b9b3-5c4c25a197a4` in `blocked` state with
`source_unverifiable` and `new_scan`, while `ScanExecutionSlot` still points
to that operation. `DBScanOperationsHandler.transition()` intends to release
blocked and interrupted operations, but `_release()` only recognised terminal
states. New starts were consequently rejected as `scan_already_active`.

## Work

1. Release the execution slot for blocked and interrupted durable operations,
   preserving the existing explicit resume/recovery lifecycle and single-start
   fencing.
2. Make the complete ZASelect activator, including its chevron, open its menu;
   retain dedicated stop-propagating clear/remove actions.
3. Add an opt-in wrapped, named chip presentation and use it for Scan platform
   and metadata-provider selections, keeping their existing selection models.
4. Update the frontend architecture note for the reusable select contract,
   run typecheck, build and scoped formatting/lint only, then commit the
   product and GSD artifacts together.

## Constraints

No browser automation, new tests, real scan, provider call, NAS access,
database reset, Redis reset or execution-slot mutation is allowed. Existing
operations retain their safe explicit recovery path.
