---
type: quick
id: 261203-kwy
slug: grouped-disc-orm-projektion
status: complete
job_id: 261203-eb68
phase_dir: .planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh
---

# Grouped-disc hashing without ORM mutation

## Scope

Replace the shallow SQLAlchemy `Rom` copy used to scan grouped Dreamcast archive
sources. The scan must use each source filename for hashing while every generated
`RomFile` remains attached to the original, session-managed catalog ROM.

## Implementation

1. Thread an optional immutable source filename through the existing ROM scan
   facade and hashing helper; derive its extension without touching `Rom` fields.
2. Remove the shallow-copy helper and invoke the existing scan implementation
   with the original ROM plus each grouped source filename.
3. Run focused static/type checks and inspect the diff. Do not add or run tests,
   start a browser, access external providers, or modify production data.

## Acceptance

- No shallow or transient copy of a mapped `Rom` is mutated for grouped scans.
- Grouped archive paths, extension selection, hashes, and generated file rows
  use the supplied source name while their `Rom` relation is the original row.
- Existing non-grouped callers preserve their behavior.
