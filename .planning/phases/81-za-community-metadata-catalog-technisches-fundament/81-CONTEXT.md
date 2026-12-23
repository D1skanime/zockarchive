# Phase 81: ZA Community Metadata Catalog, Technical Foundation - Context

**Gathered:** 2026-12-21
**Status:** Ready for planning
**Mode:** Autonomous, user-approved job specification
**Job:** `261221-5ec6`

<domain>
## Phase Boundary

Build an independently versioned, multilingual community metadata catalog in
the existing ZockArchive application. A catalog release is separate from ROMs,
components, provider raw data, files, downloads, personal metadata, and local
learning. It can be safely curated, exported, imported into staging, validated,
activated atomically, rolled back, and conservatively linked to already present
ROMs or components. Local explicit metadata and identity decisions remain
authoritative.

This phase includes the bounded administrator-only curation, import, export,
status, and provenance UI. It does not create a public contribution service,
hosting, a public repository, a new scanner/matcher/translation service, or a
media catalog.
</domain>

<decisions>
## Locked Product and Safety Decisions

- Catalog persistence is a separate local database layer with release,
  generation, entry, identifier, localized text, link, and curation-draft
  responsibilities. It must not copy catalog values into manual or provider
  columns.
- A catalog identity is `(dataset namespace, stable za_catalog_id)`. It never
  derives from a local ROM ID, component ID, filename, provider ID, or export
  invocation. Leading zeros in identifiers are significant.
- Local links target exactly one existing ROM or existing component. Imports
  never create ROMs, components, files, downloads, provider requests, media
  fetches, or learning events. A main game and an expansion remain independent.
- Automatic linking only uses unique, non-conflicting existing identifiers and
  canonical platform context. Title similarity is candidate-only. Local
  rejection, explicit correction, and confirmed provider decisions survive
  catalog updates and scans.
- Field resolution is local explicit value, then catalog value, then provider
  value, then automatic derivation. Missing catalog data never clears a lower
  layer. File facts remain local-only.
- Description resolution is locale-aware: local exact/base, catalog exact/base,
  provider exact/base, then the explicitly documented English fallback using
  source priority. It must preserve `requested_locale`, `resolved_locale`,
  source, and catalog revision. zh-CN and zh-TW are never silently equated.
- Clear in the existing description editor removes an override and permits
  fallback. This phase does not overload it with a new hidden-state meaning.
- The V1 release format is strict UTF-8 JSON manifest plus deterministic JSONL
  shards. No archive extraction, executable formats, SQL dumps, HTML, media,
  or unconstrained redirects are admitted.
- Enforce V1 bounds before activation: manifest 1 MiB, shard 64 MiB, JSONL line
  2 MiB, package 1 GiB, 200,000 entries, 32 texts, 64 aliases, 64 identifiers,
  64 relationships, depth 16, description 20,000 characters, batches 250.
- Manifest/release digest equality is idempotent. Same release ID with different
  bytes is a conflict. Snapshot, delta, and explicit tombstone have different
  semantics. Delta absence is not deletion.
- Stage, validate, and activate separately. The active generation changes only
  after complete validation and must remain coherent for resolver and dependent
  projections. Rollback is explicit and preserves local data/links visibly.
- Official packages require an established `cryptography` signature check using
  configured trusted public keys. Local/test packages cannot claim an official
  namespace and need explicit admin activation with visible trust status.
- Export is positive-field-list only. It may include only rights-confirmed,
  explicitly selected fields. It must exclude raw provider JSON, local records,
  paths, hosts, credentials, users, learning, notes, media/URLs, progress, and
  unknown nested fields.
- Every draft field and localized text stores enough rights, license,
  attribution, and provenance information to exclude unresolved content without
  excluding separately valid identifiers or own text.
- Curation is disabled unless a developer-instance configuration and existing
  admin authorization both permit it. All write/import/export actions use
  existing authentication, CSRF, visibility, owned storage, transactions, and
  background-job patterns.
- No live external metadata service is queried by this work. Fixtures are
  fictional, rights-cleared, and local.
- Before human UAT, do not add or run tests, Storybook stories, browser
  automation, or a full suite. The permitted evidence is relevant typecheck,
  lint, and build. Root performs browser UAT.

### Implementation Discretion

- Reuse the repository's SQLAlchemy, Alembic, Pydantic, RQ/Valkey, owned
  storage, and `cryptography` patterns. Split runtime modules by responsibility
  and keep new production files under the repository line-size policy.
- Finalize schema names, migration layout, task granularity, endpoint grouping,
  and adapter seams after a current-source survey. Preserve cross-dialect
  migration support.
</decisions>

<canonical_refs>
## Canonical References

- `CLAUDE.md` - repository architecture, code-size, documentation, and API
  ownership rules.
- `AGENTS.md` - canonical checkout, ki-run, GSD, pre-UAT, and deployment rules.
- `docs/BACKEND_ARCHITECTURE.md` - backend layers, database, jobs, auth, and
  owned-storage contract.
- `docs/FRONTEND_ARCHITECTURE.md` - frontend route, service, v2, and generated
  API-contract conventions.
- `backend/models/rom/_aggregate.py` - local ROM and private metadata boundary.
- `backend/models/rom/_component.py` - component boundary.
- `backend/handler/metadata/manual_description.py` - current description
  validation and fallback behavior.
- `backend/endpoints/responses/rom_types.py` - local manual-metadata contract.
- `frontend/src/v2/composables/useManualDescription/index.ts` - visible locale
  fallback/provenance behavior.
- `frontend/src/v2/composables/useManualDescription/provenance.ts` - visible
  description provenance behavior.
- `.planning/ki-run/261221-5ec6.json` - job to phase binding.
</canonical_refs>

<specifics>
## Acceptance Focus

- Preserve personal metadata, scan decisions, provider associations, games,
  components, and files across import, activation, update, rollback, and scan.
- Provide a safe local fixture package and UAT path for two existing games, one
  local private description, a mismatch, a cancellation, rollback, and offline
  behavior.
- Documentation must cover domain architecture, operating/configuration and
  data-license/trust boundaries. Do not imply legal clearance or publication.
</specifics>

<deferred>
## Deferred Ideas

- Public repository/hosting, real data publication, contributor registration,
  moderation, bulk editorial import, full key rotation, automatic translation,
  and a general matcher remain out of scope.
</deferred>

---

*Phase: 81-za-community-metadata-catalog-technisches-fundament*
*Context captured from the human-approved job specification on 2026-12-21.*
