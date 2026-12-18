---
quick_id: 261218-m45
job_id: 261218-2915
phase: 77
scope: extract-rom-file-manifest-helpers
---

# Quick plan: extract ROM file manifest helpers

Move the catalog-to-manifest relative-path and effective-manual predicates out
of the HTTP route module into a focused endpoint helper. The routes continue to
own authorization and response behavior; the extracted helper remains the
single path rule used by category mutation and inline document delivery.

## Verification

- backend Python compilation
- `git diff --check`
- no new tests and no test suite before Live-UAT
