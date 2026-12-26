---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Community evidence independence key

## Scope

Prevent identical upstream community evidence copied into differently named
catalog packages from satisfying the independent-evidence threshold twice.

## Steps

1. Derive a package-namespace-independent correlation key from the stable
   upstream provenance and semantic evidence fields.
2. Keep package-specific evidence keys for generation, release, rollback, and
   withdrawal isolation, while using the correlation key only for learning
   evidence deduplication.
3. Document the boundary and run focused Python compilation, scoped Trunk,
   and whitespace checks without tests or runtime access.
