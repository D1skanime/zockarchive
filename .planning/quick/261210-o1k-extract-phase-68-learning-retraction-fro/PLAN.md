---
quick_id: 261210-o1k
status: complete
---
# Remove the Phase 68 touch from the oversized ROM endpoint

## Cause

Phase 68 added a learning-retraction side effect to
`backend/endpoints/roms/__init__.py`. The legacy file already exceeded the
repository size limit; touching it made the size gate reject the branch.

## Implementation

Restore that endpoint to its pre-Phase-68 contents and keep manual-confirmation
learning in the focused `manual_match` helper. The repository-level retraction
capability stays available for a later focused lifecycle route; it must not be
installed by extending this legacy endpoint. Do not add or run tests.
