---
phase: 95
plan: quick-virtual-catalog-visibility
status: complete
---

# Virtual collection visibility

Virtual groups now require three members visible under the catalog predicate
and caller's ROM and platform exclusions. List, identifiers, detail, membership
and covers use the same visible membership; the unrestricted catalog keeps the
existing view-based path. Restricted ORM memberships are marked committed to
avoid writing to the view. No guard has been opened.

The three public virtual-collection endpoints were the production callers of
the aggregate readers. The ROM filter uses the membership subquery and retains
its own caller visibility filters. Architecture documentation is coordinated by
the phase owner to avoid concurrent edits.

An isolated in-memory SQLite probe exercised unrestricted identifiers, catalog
and user restrictions, group threshold, list, detail, IDs, cover selection and
absence of ORM writes. It passed. `trunk check` passed for both modified Python
files after an initial internal Trunk error; direct Ruff and Black checks also
passed. No persistent tests or real data were created. Cross-database and
concurrent-change proof remains necessary before suppression can be enabled;
catalog suppression remains blocked by its existing guard.
