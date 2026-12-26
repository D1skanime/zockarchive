---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Cross-package community revocation

## Scope

Prevent a withdrawn upstream community observation from remaining usable only
because an active package under another namespace contains an identical copy.

## Steps

1. Derive withdrawal suppression from the existing package-independent upstream
   evidence correlation key, while retaining package-local generation and
   rollback lifecycle.
2. Accept cross-package suppression only when the withdrawal key aliases the
   withdrawal record's own semantic evidence, including legacy provider-name
   aliases.
3. Reuse the resulting set through one metadata-learning merge snapshot, update
   the architecture contract, and run focused compilation, scoped Trunk, and
   whitespace verification without tests or runtime access.
