---
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
status: complete
---

# Catalog game display, immediate refresh, and link controls

Repair the Root-UAT gaps without changing the verified catalog generations or
provider data. The backend already resolves the active catalog correctly for
ROM 24; trace that projection through the ROM response and existing v2
description state so the UI uses local, catalog, provider precedence. Update
the local response state after a manual description save or clear. Expose the
existing administrator catalog-link decision endpoint through a reachable,
localized game-detail control so a confirmed link can be removed or rejected
and an ambiguous result remains visible as unlinked.

## Work

1. Inspect the ROM response and the v2 description consumers, then connect the
   effective catalog projection and provenance to the rendered overview/editor
   without mutating provider or manual metadata.
2. Update the description-edit save and clear path to refresh the shared ROM
   representation immediately, including source and resolved locale.
3. Add an accessible, localized link-status/action surface using the existing
   protected API. Preserve the conservative no-auto-link behavior for ambiguous
   catalog candidates.
4. Regenerate the frontend contract if the API schema changes, update relevant
   architecture and Root-UAT documentation, and run only changed static checks
   (no tests or browser automation before UAT).
