---
quick_id: 261218-oyx
status: complete
job_id: 261218-2915
---

# UAT rest points: dialog, readiness, manuals, and queue

## Scope

Address only the Root UAT regressions reported after `97e65f20c`. Keep the
persisted category corrections, existing queue controller, and browser-owned
download semantics intact. Root performs the authenticated browser acceptance
pass; this task supplies targeted static and service-level verification only.

## Plan

1. Correct the selection dialog's numeric width contract and compact its title,
   metadata, and footer layout without changing global dialog behavior.
2. Repair stale scanner-evidence claims and preserve a durable explicit
   unassignment so readiness and manual category projection remain independent.
   Confirm the catalog PDF content route uses its real mapped bytes and
   unmount the existing PDF integration safely during navigation.
3. Compose the queue game group as one clear primitive surface with the built-in
   collapsible indicator and localized game count, while retaining all current
   queue actions and accessibility labels.
4. Update the affected architecture documentation, run targeted compile/type/build
   checks only, review the intended diff, update quick state and summary, and
   commit the correction.

## Acceptance

- The selection dialog passes a numeric `860` width to `ZADialog`; xs behavior
  remains owned by that primitive.
- A stale PREPARING source version can be reclaimed by the scanner follow-up;
  a click still never initiates source preparation.
- Removing a manually assigned manual persists an explicit unassigned override,
  so automatic classification does not immediately re-project it as a manual.
- The PDF URL points at the catalog content endpoint with its trusted MIME route,
  and PDF teardown cannot obstruct route changes.
- Queue groups have one visual surface, retain a visible built-in disclosure,
  and show a localized games count.
