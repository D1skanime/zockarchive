---
quick_id: 261210-q8i
title: Restore non-destructive Phase 68 UAT environment
status: complete
---

# Restore non-destructive Phase 68 UAT environment

1. Confirm the missing Alembic revision is the direct `0160` successor from
   the parked learning branch and make only that file available outside the
   checkout as a read-only UAT mount.
2. Recreate only `pgdp-dev` on its existing `pgdp_default` network, without
   altering any volume or database state, and retain the temporary resources
   for the human UAT.
3. Confirm the authenticated local Dev page is reachable and inspect the Hero
   view at desktop and mobile widths without changing game data or media.
