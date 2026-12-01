---
quick_id: 261201-c6c
status: complete
completed: 2026-12-01
---

# Quality Gate line-limit repair

`endpoints.responses.rom` is now a 138-line compatibility facade. Its public
classes retain their original import path and implementation identity while
request, type, media, base-schema, and detailed-schema responsibilities live
in modules between 204 and 355 lines. `ScanPlatformRow.vue` is 434 lines;
`useScanResultCoverArt` owns its existing canonical-cover fallback state.

The unchanged inherited files reported by the gate remain documented as
follow-on Phase 54 decomposition work: database/filesystem ROM handlers,
ZATable, and ZAComboboxField. No behavior, test assertion, scan, database, or
provider call was changed.

Checks: Python syntax compilation with temporary bytecode cache, frontend
typecheck, scoped Trunk format/check, production build, and line counts passed.
The host import smoke remains blocked by its existing immutable `/app/romm`
config path; no runtime configuration was changed.
