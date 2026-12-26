---
quick_id: 261226-lcm
status: in_progress
---

# Quick task: Repair provider-attribution result persistence

## Cause

Live UAT confirmed that `ScanOperationItemResult` accepts projected
`decision_attribution` and `media_publication` fields, but the result recorder
also passed them to the `ScanOperationItem` ORM constructor. Those facts belong
only in the already supplied JSON checkpoint, so the first provider write
aborted with an invalid ORM keyword.

## Task

1. Keep checkpoint-only projection facts out of ORM value assignment for both
   newly created and existing operation items.
2. Preserve the supplied checkpoint unchanged, so attribution and actual media
   publication remain available to the existing result projection.
3. Rebuild the authorized ZA UAT app through the central adapter and repeat the
   supplied isolated scan without touching the old Dev database, NAS, or source
   package.

## Verification

- Targeted backend compilation, scoped Trunk, and whitespace validation.
- No new tests or test suites before live acceptance.
- Record only redacted UAT evidence; do not expose provider URLs or secrets.
