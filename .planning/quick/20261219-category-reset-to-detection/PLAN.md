---
id: 20261219-category-reset-to-detection
status: complete
---

# Category reset restores scanner detection

Preserve the established null-category behavior that records an explicit
Unassigned decision for manual removal. Add an explicit, backward-compatible
reset signal to the existing category endpoint so FilesTab can clear the manual
override and reveal the scanner category again. Keep source bytes and the
single mutation boundary unchanged, document the distinct semantics, and verify
the corrected UI through the approved Dev runtime without adding tests.

## Resumed Root handoff

Root owns the existing Dev runtime, `ki-run uat` and browser validation. The
agent hands over a clear small-fixture reproduction and does not change
Portainer permissions or create an alternate runtime path.
