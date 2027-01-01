---
phase: 95
plan: quick-virtual-catalog-visibility
status: complete
---

# Virtual collection visibility

Virtual groups require three members visible under the catalog predicate.
Caller-specific ROM and platform exclusions filter membership after this
threshold, preserving group existence and identifiers in normal operation.
Covers follow the catalog predicate only. As on main, a personally hidden ROM
may still contribute a cover: personal visibility does not protect cover paths.
Restricted ORM memberships are marked committed to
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
catalog suppression remains blocked by its existing guard. A resumed isolated
probe additionally verifies that a three-member group remains present when one
member is personally hidden, with two visible IDs and the original covers,
while a catalog restriction reducing the group below three suppresses it.
