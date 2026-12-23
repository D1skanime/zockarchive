# Phase 82: ZA Community Metadata Catalog, asynchronous import and protected UI - Context

**Gathered:** 2026-12-21
**Status:** Ready for planning
**Mode:** Autonomous continuation of user-approved job
**Job:** `261221-5ec6`

<domain>
## Phase Boundary

Finish the already approved catalog workflow left incomplete by Phase 81. The
existing synchronous package staging must become an owned-storage-backed
background import with visible staged validation, activation, cancellation and
failure state. The active v2 settings area must provide the minimal protected
operator UI for that flow and for explicit local-ROM/component selection,
curation drafts, per-field rights preview and local export.

This is a completion phase for the same job and branch, not an independent
community service. It preserves the deployed migration repair, conservative
scan/link integration, localized resolver work, and existing valid evidence.
</domain>

<decisions>
## Implementation Decisions

### Runtime and data safety
- Reuse the repository RQ/Valkey and owned-storage job patterns. Do not hold a
  HTTP request open while a package is parsed or activated.
- Package bytes live only in a bounded owned job area. A task validates and
  stages them, and activation remains a separate intentional admin action.
- Never delete or reset database volumes, personal data, ROMs, components,
  files, links, provider metadata or manual metadata. Keep the canonical
  Portainer deployment as the only persistent runtime.

### UI boundary
- Add the smallest v2 settings feature that exposes package selection/status,
  staged-generation inspection and activation, plus explicit catalog-draft
  selection, rights-aware field preview and local export.
- Use existing ZA primitives, `useCan`, localized strings, normal form/loading
  and snackbar patterns. No general administration redesign and no public
  contribution endpoint.
- Root, not this job, performs browser UAT on desktop and mobile. The job must
  not run browser automation or create an alternate UAT stack.

### Contract and verification
- An unresolved rights field excludes only itself. Separately rights-confirmed
  fields in the same draft remain exportable.
- Locale changes must fetch the actual catalog-resolved response, and visible
  provenance must be localized rather than debug text.
- Before Root UAT, perform only allowed static checks, build/typecheck and
  targeted technical diagnostics. Do not add or run tests or full suites.
- Provide fictional, locally generated fixtures and concrete Root click paths.
</decisions>

<code_context>
## Existing Code Insights

- Phase 81 provides the catalog models, migration, importer, generation
  activation, resolver, scan relink point, curation exporter, protected API,
  generated contract and initial settings surface.
- `backend/tasks/manual/` and the owned storage handlers provide the task and
  durable staging conventions to reuse.
- `frontend/src/v2/views/Settings` already hosts catalog-generation settings;
  `GameDetails.vue` now refreshes the resolved response when the UI locale
  changes.
</code_context>

<specifics>
## Acceptance Focus

- A normal admin can upload a fictional package, observe queued/running/error
  or staged state, inspect trust/source/namespace and explicitly activate it.
- A developer-enabled admin can explicitly choose one local game or component,
  revisit its stable draft, inspect fields that are exportable or excluded by
  rights, and produce a local-only export.
- The canonical `pgdp-dev` starts with its existing data after the migration
  and remains healthy through the adapter-managed restart.
</specifics>

<deferred>
## Deferred Ideas

- Public submission, hosting, repository publication, moderation, real data
  publication, full key rotation and an all-purpose catalog management system
  remain out of scope.
</deferred>

---

*Phase: 82-za-community-metadatenkatalog-asynchroner-import-und-gesch-t*
*Context captured from the human-approved job continuation on 2026-12-21.*
