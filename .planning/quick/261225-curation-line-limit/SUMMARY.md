---
quick_id: 261225-curation-line-limit
status: complete
job_id: 261224-3ae8
---

# Community curation line-limit repair

## Outcome

Extracted private draft creation, reviewed-field persistence, portable learning
proposals, package export, and evidence-withdrawal export into the cohesive
`MetadataCatalogCuration` database boundary. The generation lifecycle handler
continues to own activation, rollback, and catalog-link state.

Extracted the generation-list UI, including activation, rollback, refresh, and
withdrawal controls, from the draft/import view. The parent only signals a
reload after an import reaches the staged state.

## Verification

- `metadata_catalog_handler.py`: 292 lines, under the 450-line quality limit.
- `MetadataCatalogGenerations.vue`: 398 lines, under the 450-line quality limit.
- Focused Python compile, Trunk format/check, frontend typecheck, and whitespace
  validation passed.
- No tests or test suites were added or started, and no browser, runtime,
  database, provider, Docker, NAS, Portainer, or deployment action ran.

## Documentation

No architecture documentation change was needed. This is an internal
responsibility extraction; API routes, data contracts, and operator workflow
remain unchanged.
