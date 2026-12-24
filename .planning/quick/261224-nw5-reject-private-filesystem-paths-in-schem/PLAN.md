---
quick_id: 261224-nw5
job_id: 261224-3ae8
status: planned
---

# Reject private filesystem paths in schema-2 community evidence imports

## Objective

Keep community learning evidence portable by rejecting absolute POSIX paths,
Windows drive paths, and UNC paths at the schema-2 package boundary before
the importer can stage them. Reuse the same strict path check when projecting
reviewed private curation evidence for export.

## Scope

- Add one shared path-shape predicate in `backend/handler/metadata_catalog/package.py`.
- Apply it to every free-text field of `CatalogLearningEvidenceInput`, including
  original naming context, aliases, and provenance, while preserving ordinary
  title text such as `C: The Game`.
- Replace the curation-only duplicate check with that package-boundary helper.
- Do not add or run tests, access runtime services, or change database state.

## Verification

Run only focused Python bytecode compilation, scoped Trunk validation when
available, and Git diff/whitespace inspection. Confirm the importer continues
to validate package entries before staging and that schema-2 evidence with a
private path fails model validation there.
