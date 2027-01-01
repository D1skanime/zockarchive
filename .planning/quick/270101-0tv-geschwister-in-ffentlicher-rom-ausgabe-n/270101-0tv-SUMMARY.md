---
quick_id: 270101-0tv
status: complete
---

# Public sibling visibility

The public list's sibling projection and public relationship loaders now apply
the dormant catalog predicate. Physical scan readers retain their full sibling
graph. With a restricted predicate, public and physical loads refresh an
already loaded graph in the caller's session. The default predicate still
admits every ROM and suppression remains disabled.

The temporary `$TMPDIR/za94-sibling-visibility.py` probe used populated SQLite
ORM rows and the actual decorated detailed, simple and physical ID handlers,
the actual sibling projection, the detail endpoint function body and list page
serialization. With a synthetic exclusion, public siblings changed from
`[2, 3]` to `[3]`, physical siblings remained `[2, 3]`, and both directions of
reloading the same retained ORM instance in a session passed. For the narrow
synthetic schema the probe replaced broad hydration and schema serialization;
it did not exercise HTTP authentication, the complete database schema, or a
real scan. No permanent tests or browser checks were added.

Scoped Trunk, Python 3.13 compilation and `git diff --check` passed. The
catalog suppression coverage guard remains closed.
