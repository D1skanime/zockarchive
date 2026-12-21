# Phase 81 Research: Community Metadata Catalog

## Current-code findings

- `Rom.manual_metadata`, provider metadata and component metadata are local
  state. They cannot be reused as catalog persistence without violating local
  ownership and provenance.
- `manual_description.py` validates BCP-47-like tags and 20,000-character
  descriptions, but its fallback ordering differs from the active v2
  composable. A catalog resolver must be one shared projection, with the v2
  composable reduced to a compatible client adapter.
- `Platform.id` is installation-local. A catalog must store canonical platform
  keys and resolve them against local platform/provider facts at lookup time.
- Existing export endpoints create library-oriented XML/text files in owned
  storage. They are not safe catalog formats and must not be extended by
  serializing ORM instances.
- The application already has SQLAlchemy/Alembic, protected routes, generated
  OpenAPI types, `cryptography`, owned storage policies, RQ tasks and scan
  operation/version fences. Reuse them rather than introduce infrastructure.

## Implementation shape

Use a focused `metadata_catalog` model/handler family. Persist releases and
generations separately from immutable entry projections. Links contain exactly
one local target through nullable ROM/component columns plus a database check
constraint. Catalog identifiers are indexed by namespace, value, platform key,
and contextual variant fields. Link updates use existing version checks and do
not touch `Rom` provider or manual columns.

The import handler streams bounded JSONL into an owned staging directory. It
rejects duplicate JSON keys, unknown fields, non-UTF-8 input, traversal,
oversize values, invalid references and invalid signatures before any active
generation changes. It writes a staged generation transactionally, verifies
the manifest digest and configured public-key trust state, then atomically
selects it. Rollback selects a previously verified generation only. The active
generation is read through one repository query so resolver/link projections
cannot mix generations.

The curation exporter accepts only typed draft projections with explicit rights
records. It constructs manifest and JSONL rows from a positive DTO allow-list,
not from `Rom` or provider JSON. Fixtures contain invented metadata only.

## Risks and mitigations

- Cross-dialect checks/indexes require hand-reviewed Alembic and no JSON-DB
  behaviour assumptions.
- A large import must stream at 250 entries and calculate space before staging;
  it cannot materialize all entries in memory.
- No pre-UAT tests are allowed. Plans therefore use static type/lint/build
  evidence only and defer executable acceptance cases to post-UAT regression.
- Generated frontend API types require the backend to be running. Keep their
  regeneration and typecheck in the final integration wave, without browser
  automation or external provider traffic.

## Plan boundary

Eight or fewer plans are sufficient: core schema, strict package validation,
generation importer, resolver/link/scan integration, curation exporter,
protected API, minimal v2 UI, documentation and static/UAT handoff.
