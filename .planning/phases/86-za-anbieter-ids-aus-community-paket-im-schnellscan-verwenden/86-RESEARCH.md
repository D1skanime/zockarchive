# Phase 86: ZA: Anbieter-IDs aus Community-Paket im Schnellscan verwenden - Research

**Researched:** 2026-12-26
**Domain:** Conservative metadata scan enrichment from an approved metadata-catalog generation
**Confidence:** HIGH for existing code paths and package shape, MEDIUM for the live-provider UAT outcome because it must not be exercised before human UAT.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- Only active, approved community references from the imported package may be considered for an unassigned title.
- Identity is unique only when platform, provider, and corroborating identity evidence agree. Region, edition, and series remain distinct.
- Personal confirmed mappings and exact hash evidence take precedence. Imported evidence retains Community provenance and never becomes a personal learning confirmation.
- Ambiguous, revoked, conflicting, or insufficiently evidenced candidates must remain unassigned with an attributable reason.
- A selected reference is fetched by its provider-qualified ID through the existing provider adapter and its result is validated before the regular scan applies it.
- Existing catalog, confidence, rollback, learning, and media ownership rules remain authoritative. Do not add another pipeline or mutate complete records on every scan.
- Missing media may be imported through the existing bounded role selection and retrieval rules. Existing protected, manual, and deliberately cleared media stays authoritative.
- A provider error is an explicit outcome, never success inferred from an existing file, name similarity, or incidental hash match.
- Inspect the supplied manifest and JSONL model before implementation. Extend the compatible package format only if a required identity fact is absent, and regenerate the private package only from already evidenced data.
- Do not manually populate expected provider IDs in a result database.
- Preserve the package, existing evidence, and predecessor lifecycle contracts.
- The acceptance run uses the same 52 read-only NAS folders in an empty isolated Dev database and separate media path. The old Dev database and media remain untouched and NAS paths are never written.
- Report the source of each adopted ID, actual provider calls, saved media, open references, and provider errors. Compare a small identical sample without community evidence. The data logger remains unassigned.
- Treat ScreenScraper 403 as a separately documented provider failure. Do not retry external providers in loops or use live third-party lookups during verification.

### the agent's Discretion

- Choose the smallest compatible schema, resolver placement, database migration details, and internal observability shape after inspecting the existing Phase 85 contracts.
- Split the work into at most eight dependency-ordered plans and include documentation updates for every changed responsibility or data flow.

### Deferred Ideas (OUT OF SCOPE)

None. Browser/live UAT, post-approval tests, release, tag, production update, and any public publication are outside this phase.
</user_constraints>

## Summary

The private schema-2 package is already compatible with the Phase 85 import model. Its manifest declares one snapshot shard with 51 entries, and the inspected entry shape carries a stable catalog ID, platform-qualified provider identifiers, plus a separately bounded `learning_evidence` array. The job evidence records 138 provider references and 48 active learning examples. No package-field extension is justified before implementation. [VERIFIED: private package manifest, entries-00001.jsonl, RESULT.md]

The baseline failure has one narrow cause: `DBMetadataCatalogHandler.link_scanned_rom_if_unique()` only links a newly scanned ROM after an ID is already stored on that ROM. It does not resolve an unassigned scan source context to an active catalog identity or copy a provider-qualified reference into a scan decision. The scan's existing learning resolver does fetch and validate provider IDs, but its `EXACT` targets presently originate only from personal exact links. [VERIFIED: `backend/handler/database/metadata_catalog_handler.py`, `backend/handler/metadata/learning/scan_decision.py`, `backend/handler/scan_metadata_primary_providers.py`, `backend/handler/scan_metadata_secondary_providers.py`]

**Primary recommendation:** Add one read-only, generation-tokened community exact-reference projection that proves a source context to one catalog identity and one provider target. Merge it below personal exact/hash authority into `ScanDecisionResolver`, then let the existing provider-by-ID, response validation, scan application, catalog-link, provider-observation, and media-publication paths run unchanged.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|---|---|---|---|
| Active approved community-reference resolution | Database / Storage | API / Backend | The active catalog generation, revocation, validity, and provider facts are generation-local database state. [VERIFIED: `community_evidence_projection.py`, `metadata_catalog.py`] |
| Per-ROM decision ordering and fail-open reasons | API / Backend | Database / Storage | `ScanDecisionResolver` owns bounded decision construction and cache-token stability checks. [VERIFIED: `scan_decision.py`] |
| Provider-qualified ID retrieval and response validation | API / Backend | External provider adapter | Existing scan provider fetchers call the typed adapters and `learned_provider_result_is_valid()` checks provider ID plus platform. [VERIFIED: `scan_metadata_*providers.py`, `scan_metadata_application.py`] |
| Catalog association after a validated native ID | Database / Storage | API / Backend | `link_scanned_rom_if_unique()` is the accepted catalog-link writer and only acts on provider IDs already durable on the ROM. [VERIFIED: `metadata_catalog_handler.py`, `scan_metadata_pipeline.py`] |
| Bounded owned-media import | API / Backend | Storage | Existing scan publication retains provider media only from ID-confirmed results and applies existing suppression and admission policy. [VERIFIED: `scan_rom_identification_media.py`, `provider_media_projection.py`, `provider_media_refresh.py`] |
| UAT attribution | API / Backend | Database / Storage | Existing scan worker observations record provider selection, request count, result, warnings, and source evidence; Phase 86 must extend the reportable community-origin outcome without logging URLs or secrets. [VERIFIED: `scan_provider_execution.py`, `scan_metadata_result.py`, `scan_operation_projection.py`] |

## Existing Lifecycle and Required Insertion Point

```text
Read-only scan source context + platform
        |
        v
ScanDecisionResolver
  | personal exact links / hash-first existing scanner authority
  | active catalog generation snapshot, only approved + active + valid evidence
  |-- personal target conflict, ambiguous catalog identity, revoked/conflicted data --> OPEN (reason)
  `-- exactly one provider-qualified catalog target --> EXACT, origin=community
        |
        v
Existing provider fetcher: get_rom_by_id(target)
        |
        |-- provider response ID/platform mismatch or provider error --> no assignment, recorded outcome
        `-- matching provider response --> existing metadata application
                                      --> existing unique catalog linker
                                      --> existing bounded media inventory/publication
```

1. `prepare_scan_metadata_context()` builds the source context once before any provider call and invokes the singleton `ScanDecisionResolver`. This is the correct entry point, not a second scan loop or endpoint. [VERIFIED: `backend/handler/scan_metadata_context.py`]
2. `ScanDecisionResolver.resolve()` already checks personal derived-state stability, then calls `LearningEvidenceMerger.snapshot()` and rejects changing community tokens. It is the smallest place to return community exact targets and auditable reason codes. [VERIFIED: `backend/handler/metadata/learning/scan_decision.py`]
3. The existing community projection filters active generation, platform, supported provider namespace, lifecycle state, validity window, and retractions. Its current output is deliberately lower-priority search evidence. Phase 86 should extend that read-only boundary or add a sibling projection in the same catalog package, not query catalog tables from scan providers. [VERIFIED: `backend/handler/metadata_catalog/community_evidence_projection.py`, `backend/handler/metadata/learning/evidence_merge.py`]
4. `primary_provider_fetches()` and `secondary_provider_fetches()` already prefer a learned exact ID only when the scan decision is `EXACT` and the ROM has no current ID. Each successful response is guarded by `learned_provider_result_is_valid()`. Preserve this order and use the same functions for community targets. [VERIFIED: `scan_metadata_primary_providers.py`, `scan_metadata_secondary_providers.py`, `scan_metadata_application.py`]
5. Existing provider fetch eligibility still gates by enabled metadata source and platform support. A catalog target must not bypass disabled sources, unsupported platforms, normal hash handling, or the normal fallback behavior. [VERIFIED: `scan_metadata_primary_providers.py`, `scan_metadata_secondary_providers.py`, `scan_metadata_pipeline.py`]
6. `link_scanned_rom_if_unique()` must remain post-validation catalog association. Its present identifier-only behavior explains the zero-link baseline and must not be replaced by title linking. [VERIFIED: `metadata_catalog_handler.py`, private `RESULT.md`]

## Data Model and Resolver Contract

### Existing durable model

| Record | Existing responsibility | Phase 86 use |
|---|---|---|
| `CatalogEntry` + `CatalogIdentifier` | Generation-local stable catalog entry and external provider identifiers. | Use identifiers only after the source context has uniquely resolved the entry. Do not use title alone. [VERIFIED: `backend/models/metadata_catalog.py`] |
| `CatalogCommunityIdentityLink` | Generation-local tuple of catalog identity, platform, provider namespace and provider ID. | The direct provider-qualified target joined to vetted community evidence. [VERIFIED: `metadata_catalog.py`, `importer.py`] |
| `CatalogCommunityEvidence` | Original context, aliases, provenance, revision, validity, state and retraction data. | Supplies the corroborating evidence needed to resolve the input name conservatively. [VERIFIED: `metadata_catalog.py`, `community_evidence_projection.py`] |
| `CatalogGeneration.community_projection_version` | Invalidates community read projections on activation, rollback, or failed generation state. | Include unchanged in every resolver cache key. [VERIFIED: `metadata_catalog_handler.py`, `scan_decision.py`] |
| `CatalogLocalLink` | Explicit local accepted/rejected catalog association. | Continue to respect an existing accepted or rejected link, never overwrite it due to a community suggestion. [VERIFIED: `metadata_catalog_handler.py`, `rom_resolution.py`] |

### Recommended new read-only value

Use a frozen value object adjacent to `CatalogCommunityEvidenceSuggestion`, for example `CatalogCommunityExactReference`, with at least:

- `catalog_id`, `platform_key`, normalized scan-provider namespace, `provider_id`, and the existing `generation_id`, `community_projection_version`, and validity boundary.
- Source provenance sufficient to label the decision as `community`, without copying it into personal `MetadataLearningEvent` or `MetadataLearningLink` tables.
- The matched evidence key and an explicit source-context digest or canonical context fields, so an operation record can explain why an ID was adopted without retaining a raw private path. [VERIFIED: `CatalogCommunityEvidenceSuggestion` fields and `stable_evidence_key()` usage in `community_evidence_projection.py`, `importer.py`]

The resolver should return a community target only when all of the following are true:

1. the active generation is trusted/approved by the existing importer and evidence is active, valid, and not retracted or conflicted;
2. platform key and normalized provider namespace agree;
3. one canonical source context matches one active evidence record, including the evidence's protected region, edition, serial, sequel, and language signals;
4. every corroborating record points to the same catalog identity and same provider ID; and
5. no personal exact link, exact hash/provider path, or local rejected/accepted catalog link has higher authority.

Any no-match, multiple catalog IDs, multiple IDs for one provider, mismatching protected signal, stale generation token, invalid provider namespace, revocation, or provider failure returns `OPEN` with a stable attributable reason. It must not become `SUGGESTION`, title fallback, or a copied personal confirmation. This matches the predecessor's fail-open ordering and protected-signal policy. [VERIFIED: `scan_decision.py`, `features.py`, `community_evidence_projection.py`, Phase 85 `85-VERIFICATION.md`]

### Package compatibility finding

The inspected Game Boy entries already include all facts needed by the proposed projection: `platform_key`, entry `identifiers`, `learning_evidence.identity`, `learning_evidence.provider`, original naming context, aliases, provenance, revision, state, validity, conflict, and retraction fields. The package needs no schema or migration change unless implementation proves that a specific active entry lacks a required durable fact. If that happens, extend schema 2 compatibly and regenerate only from existing evidenced records, as required by context. [VERIFIED: private `entries-00001.jsonl`, `backend/handler/metadata_catalog/package_schema.py`, Phase 85 plan 05]

## Standard Stack

No external package is required or recommended. Use the established Python 3.13, SQLAlchemy model/query, Pydantic schema-2 DTO, Alembic only if persistence changes are proven necessary, and existing typed provider handlers. [VERIFIED: `CLAUDE.md`, `.claude/skills/backend-development/SKILL.md`, current backend modules]

| Existing component | Purpose in this phase | Required rule |
|---|---|---|
| `ScanDecisionResolver` | Single conservative decision boundary. | Add no independent resolver or scan pass. [VERIFIED: `scan_decision.py`] |
| `community_evidence_projection.py` | Generation-aware catalog read boundary. | Keep catalog reads read-only and tokened. [VERIFIED: module docstring and implementation] |
| `scan_metadata_*providers.py` | Existing per-provider ID retrieval. | Reuse `get_rom_by_id`, source/platform eligibility and bounded normal fallback. [VERIFIED: provider modules] |
| `learned_provider_result_is_valid()` | Provider response identity check. | Require it for every adopted community target. [VERIFIED: `scan_metadata_application.py`] |
| `publish_identified_rom_media()` | Existing bounded provider-media inventory and publication. | Do not create a community media downloader. [VERIFIED: `scan_rom_identification_media.py`] |
| Scan observations/results | Existing provider and item outcome reporting. | Add origin/reason only through the established URL-free operation projection. [VERIFIED: `scan_provider_execution.py`, `scan_metadata_result.py`] |

## Architecture Patterns

### Pattern 1: Projection-first, provider-validated adoption

**What:** Resolve only a stable provider-qualified target from an active catalog projection, fetch the target via its native provider adapter, then apply it only if the returned provider ID confirms that target.

**Use:** Every community-derived provider ID in this phase.

**Do not:** assign a provider ID directly to `Rom`, call a provider from catalog import, treat a matching filename or existing image as proof, or write an imported reference into personal learning tables. [VERIFIED: `scan_metadata_application.py`, `scan_metadata_pipeline.py`, Phase 85 verification]

### Pattern 2: Versioned read snapshots fail open

**What:** Cache a decision only with personal derived-state plus catalog generation/projection/validity tokens, then re-read before consuming it.

**Use:** The exact-reference projection should carry the same token contract already used by the community evidence merger.

**Do not:** cache an active provider ID independently of generation activation, rollback, or retraction. [VERIFIED: `scan_decision.py`, `evidence_merge.py`, `community_evidence_projection.py`]

### Pattern 3: Existing media path owns all media I/O

**What:** A valid provider response contributes an inventory, then existing role admission, suppression, duplicate, ownership, and selection logic decides what is fetched and stored.

**Use:** Only when an adopted ID has completed the ordinary scan application path and media is absent or pending.

**Do not:** re-download complete media on each quick scan, override manual/cleared/protected media, or assume a provider ID implies a usable media URL. [VERIFIED: `scan_rom_identification_media.py`, `provider_media_refresh.py`, `docs/BACKEND_ARCHITECTURE.md`]

## File-Level Implementation Map

| File | Planned responsibility | Notes |
|---|---|---|
| `backend/handler/metadata_catalog/community_evidence_projection.py` or one focused sibling | Resolve active, uniquely corroborated community exact references from existing generation-local rows. | Prefer a sibling only if it keeps search-suggestion and exact-reference concerns small. No duplicate lifecycle logic. |
| `backend/handler/metadata/learning/evidence_merge.py` | Expose a merged, provenance-labelled exact-reference view below personal exact links. | Preserve cross-package independence and retraction behavior. |
| `backend/handler/metadata/learning/scan_decision.py` | Order personal/hash authority, community exact target, open outcome and stable reason codes. | Keep module under 500 logical lines. Extract focused helper if needed. |
| `backend/handler/scan_metadata_context.py` | Pass no new network or write authority. | Ideally unchanged except typed decision data is consumed automatically. |
| `backend/handler/scan_metadata_primary_providers.py` and `scan_metadata_secondary_providers.py` | Reuse the existing by-ID branches for supported providers. | Ensure source eligibility and `mark_provider_invoked()` cover exact-ID calls consistently. |
| `backend/handler/scan_metadata_application.py` | Preserve response-ID validation and, if necessary, make origin/reason observable. | No direct assignment fallback. |
| `backend/handler/scan_metadata_result.py`, `scan_operation_projection.py`, or existing typed observation module | Record community source, chosen provider, provider call/result, open reason and media outcome without URLs/secrets. | Reuse operation report structure, avoid raw private paths. |
| `docs/BACKEND_ARCHITECTURE.md` | Document precedence and the catalog-to-scan data flow. | Required by repository documentation policy. |
| `docs/METADATA_CATALOG.md` | Document that active references are scan hints resolved via provider validation, not imported ROM assignments/media bytes. | Required by repository documentation policy. |

No migration should be planned by default. Current schema-2 rows and active-generation state hold the necessary data. Only add a migration if a durable observability field cannot be derived from existing operation evidence, and justify why a read-only projection cannot supply it. [VERIFIED: existing model and package data]

## Don't Hand-Roll

| Problem | Do not build | Use instead | Why |
|---|---|---|---|
| Provider request from a catalog ID | A new HTTP client or catalog downloader | Existing provider handler `get_rom_by_id()` | Existing adapters normalize provider data and participate in scan diagnostics. [VERIFIED: scan provider modules] |
| Identity acceptance | Filename equality or direct ROM ID write | Existing response-ID validation plus scan application | A provider result remains authoritative only after native-ID confirmation. [VERIFIED: `learned_provider_result_is_valid()`] |
| Media fetch/selection | Community-package media importer | Existing provider-media inventory/publication | Existing code owns role bounds, suppression, duplicate handling and manual selection. [VERIFIED: `scan_rom_identification_media.py`, `provider_media_refresh.py`] |
| Lifecycle invalidation | Static in-memory catalog ID map | Generation/projection/validity token contract | Rollback, activation and retraction must invalidate decisions. [VERIFIED: catalog and resolver modules] |
| Audit log | Separate Phase 86 table of raw evidence | Existing scan operation observations and result projection | Preserves lifecycle reporting and avoids private path/provider URL duplication. [VERIFIED: `scan_provider_execution.py`, `scan_metadata_result.py`] |

## Common Pitfalls

### Direct catalog-ID assignment

Writing the package's ID onto a scanned ROM before the provider confirms it would bypass `learned_provider_result_is_valid()`, manufacture a catalog link, and make a provider failure look successful. Prevent it by retaining the existing fetch-then-validate-then-apply sequence. [VERIFIED: `scan_metadata_application.py`, private `RESULT.md`]

### Using catalog entry title or aliases as an identity key

Titles and aliases are display/search facts, not sufficient identity proof. Require one canonical source-context match and congruent protected signals, then require exactly one catalog identity and provider target. Distinct regions, editions, sequels, serials, and platforms remain open. [VERIFIED: Phase 86 context, `scan_decision.py`, Phase 85 verification]

### Letting community data become personal learning

Calling personal confirmation or repository write paths during import or resolution would violate provenance and alter ranking. The Phase 85 catalog boundary is explicitly generation-local and read-only to the merger. [VERIFIED: `importer.py`, `evidence_merge.py`, Phase 85 summaries]

### Bypassing provider enablement or normal scan bounds

An approved reference is not permission to use a disabled provider, an unsupported platform, or an unbounded retry. Reuse the existing provider predicates, single ID request path, error classification, and normal fallback. ScreenScraper HTTP 403 must remain an explicit failed provider result with no retry loop. [VERIFIED: `scan_metadata_*providers.py`, `scan_provider_execution.py`, private `RESULT.md`]

### Re-filling already complete media

Media publication must begin from an actual validated provider response and retain existing protected/manual/cleared selection state. QUICK scan must not become a refresh loop. [VERIFIED: `scan_rom_identification_media.py`, `docs/BACKEND_ARCHITECTURE.md`]

### Losing UAT attribution

If source origin is only inferred from final ROM IDs, the UAT cannot distinguish a community ID from hash/name/provider fallback. Carry an explicit, URL-free decision-origin and open/failure reason through the existing operation report. [VERIFIED: Phase 86 context, `scan_metadata_result.py`, `scan_provider_execution.py`]

## Documentation Requirements

- `docs/BACKEND_ARCHITECTURE.md` must describe the new catalog-active-reference to scan-decision path, precedence ordering, provider validation, fail-open states, cache invalidation and ownership boundary for media. [VERIFIED: `CLAUDE.md` documentation policy]
- `docs/METADATA_CATALOG.md` must state that package references remain portable provider references, are neither direct ROM assignments nor media, and take effect only during a later normal scan with provider validation. [VERIFIED: `docs/METADATA_CATALOG.md`, Phase 86 context]
- Add concise domain comments at the read projection and decision boundary describing the invariant that imported Community evidence cannot promote itself to personal confirmation and never bypasses provider validation. [VERIFIED: `CLAUDE.md` documentation policy]

## UAT Isolation and Evidence Plan

The implementation plans must reserve UAT as a later, controlled procedure, not an implementation shortcut:

1. Before any isolated migration or scan, verify the target database, separate media path, cache namespace, and read-only source mount. Do not touch the running `romm` Dev database, durable media, NAS contents, or permanent stack. [VERIFIED: Phase 86 context and job instructions]
2. Use the supplied schema-2 package through the ordinary staged import and activation path, then scan the same 52 read-only folders in the isolated environment. Do not manually seed expected ROM provider IDs. [VERIFIED: Phase 86 context, private `RESULT.md`]
3. Persist/report, per title, decision origin (`community`, `hash`, or `name`), adopted provider-qualified ID, actual provider observations, saved-media outcomes, no-decision reason, and provider-failure class. Use URL-free operation records and do not log secrets or resolved environment values. [VERIFIED: Phase 86 context, `scan_metadata_result.py`, `scan_provider_execution.py`]
4. Run one small identical comparison sample with no active community generation. The data logger must remain unassigned in both paths. ScreenScraper 403 is a separately reported failure, not a retry target or proof that other supported providers failed. [VERIFIED: Phase 86 context, private `RESULT.md`]
5. Do not add tests or run any test suite before live acceptance. Pre-UAT technical evidence is limited to targeted compile/typecheck, lint, and build selected by the executor. Browser verification is performed by the human. [VERIFIED: job instructions, Phase 86 context]

## Validation Architecture

`workflow.nyquist_validation` is enabled, but the job's explicit pre-UAT rule overrides ordinary test creation/execution. Do not create tests, guard tests, fixtures, browser harnesses, or run test suites in this phase before human approval. [VERIFIED: `.planning/config.json`, job instructions]

| Requirement | Pre-UAT evidence | Deferred validation |
|---|---|---|
| Approved unique community reference drives a provider-by-ID fetch | Focused static/type/lint/build evidence only. | Isolated 52-folder UAT with provider observations. |
| Ambiguous/revoked/conflicting evidence stays open | Static inspection and type/lint/build only. | UAT report including open reason. |
| Provider error cannot be reported as success | Static inspection of existing error/result path and type/lint/build only. | Isolated UAT, including ScreenScraper 403 documentation. |
| Media follows existing bounded ownership rules | Static inspection and type/lint/build only. | Isolated UAT, actual stored media and manual/protected preservation. |

## Security Domain

| ASVS category | Applies | Standard control |
|---|---|---|
| V4 Access Control | Yes | Do not add routes or bypass protected catalog workflows. [VERIFIED: backend architecture and existing catalog handlers] |
| V5 Input Validation | Yes | Reuse strict schema-2 DTOs, provider namespace normalization, platform qualification and response-ID validation. [VERIFIED: `package_schema.py`, `provider_namespaces.py`, `scan_metadata_application.py`] |
| V8 Data Protection | Yes | Keep package/private evidence read-only, omit raw paths/provider URLs from reports, and never expose secrets. [VERIFIED: job instructions, operation-report implementation] |
| V10 Malicious Code | Yes | No new package or executable payload support. Community data stays declarative and staged. [VERIFIED: Phase 85 package contract] |

## Environment Availability

| Dependency | Required by | Availability conclusion | Fallback |
|---|---|---|---|
| Existing ZA backend + catalog importer | Implementation and later UAT | Present in repository, runtime must only be prepared through the approved Portainer adapter by the executor/UAT procedure. [VERIFIED: source tree, job instructions] | None |
| Private GB package | Isolated UAT input | Present read-only at the supplied path and already schema-2 shaped. [VERIFIED: manifest and JSONL] | None |
| External providers | Later provider-by-ID UAT | Deliberately not probed during research or pre-UAT verification. ScreenScraper baseline is 403. [VERIFIED: private `RESULT.md`] | Record failed/open outcome, do not retry-loop |
| 52 read-only NAS folders | Later isolated UAT | Not accessed during research. [VERIFIED: Phase 86 context] | Block UAT if unavailable, never substitute live third-party searches |

## Assumptions Log

| # | Claim | Section | Risk if wrong |
|---|---|---|---|
| A1 | Existing scan-operation projection can carry an additional URL-free community-origin/reason field without a migration. | UAT attribution | If false, a narrowly scoped migration or existing extensible checkpoint field must be chosen during planning. |
| A2 | All 51 package entries that need adoption have an active evidence record with protected context sufficient for exact resolution. | Package compatibility | Entries lacking such evidence must remain open, not be filled from identifiers alone. |

Both assumptions are intentionally implementation gates, not authorization to relax the conservative rules. [ASSUMED]

## Resolved Research Questions

1. **Can every required provider-qualified reference be represented by the current scan adapters?**
   - **RESOLVED:** `CATALOG_TO_SEARCH_PROVIDER_NAMESPACE` permits only `igdb`, `launchbox`, `moby`, and `ss` (including the catalog spelling `screenscraper`). Those exact keys each have an existing scan-provider path that consumes `ScanDecision.exact_target_for()` and validates a by-ID response before application. The package may retain other provider identifiers as provenance, but this phase must classify each unsupported namespace as `OPEN` with a stable `unsupported_provider` reason. It must neither create an adapter nor substitute a title/name search. [VERIFIED: `backend/handler/metadata_catalog/provider_namespaces.py`, `backend/handler/scan_metadata_primary_providers.py`, `backend/handler/scan_metadata_secondary_providers.py`]

2. **Does the operation checkpoint schema already have an appropriate extensible decision-origin field?**
   - **RESOLVED:** `ScanOperationItem.checkpoint` is an existing JSON projection carrier passed by `record_provider_result()` to `DBScanOperationsHandler.record_worker_item()` and consumed by `scan_operation_projection.py`. Add a bounded, URL-free `community_reference` object there, containing only `decision_origin`, selected supported provider key/ID, `open_reason`, provider-result status, and bounded media outcome. This requires no migration, no new table, and no raw package/path/URL data. The public response model/projection should surface only safe bounded fields when UAT reporting needs them. [VERIFIED: `backend/models/scan_operation.py`, `backend/handler/scan_metadata_result.py`, `backend/handler/scan_operation_projection.py`, `backend/endpoints/responses/scan_operations.py`]

## Sources

### Primary

- [VERIFIED: Phase 86 `86-CONTEXT.md`] Locked scope, safety boundary and UAT requirements.
- [VERIFIED: Phase 85 `85-CONTEXT.md`, `85-05-PLAN.md`, `85-06-PLAN.md`, `85-05-SUMMARY.md`, `85-06-SUMMARY.md`, `85-VERIFICATION.md`] Existing community package lifecycle and invariants.
- [VERIFIED: private `manifest.json`, `entries-00001.jsonl`, `RESULT.md`] Supplied package format and baseline result.
- [VERIFIED: `backend/handler/metadata/learning/scan_decision.py`, `evidence_merge.py`, `scan_metadata_context.py`] Existing decision lifecycle.
- [VERIFIED: `backend/handler/metadata_catalog/community_evidence_projection.py`, `metadata_catalog_handler.py`, `models/metadata_catalog.py`, `importer.py`] Catalog persistence and active projection.
- [VERIFIED: `backend/handler/scan_metadata_pipeline.py`, `scan_metadata_*providers.py`, `scan_metadata_application.py`, `scan_rom_identification_media.py`] Existing scan, provider and media lifecycle.
- [VERIFIED: `docs/BACKEND_ARCHITECTURE.md`, `docs/METADATA_CATALOG.md`, `CLAUDE.md`, `AGENTS.md`] Architecture and repository constraints.

## Metadata

**Confidence breakdown:**

- Existing lifecycle and data model: HIGH, directly traced in source and predecessor artifacts.
- Package compatibility: HIGH for the inspected package shape, MEDIUM for all-record semantic sufficiency until the resolver inventory is implemented.
- UAT outcome: MEDIUM, intentionally untested and provider-dependent.
- Recommended architecture: HIGH, it reuses existing responsibility boundaries and avoids a parallel pipeline.

**Research date:** 2026-12-26
**Valid until:** implementation begins or a catalog/scan lifecycle change lands.

## RESEARCH COMPLETE

**Phase:** 86 - ZA: Anbieter-IDs aus Community-Paket im Schnellscan verwenden

### Key Findings

- The baseline has no catalog-ID transfer because catalog linking starts only after a ROM already holds a provider ID.
- The current resolver and provider fetchers already support the safe provider-by-ID and response-validation path, but exact targets originate only from personal links.
- Schema 2 and the supplied package already contain the required identity, provider, provenance, lifecycle and protected-context facts, so no format change is currently warranted.
- The smallest safe design is an active-generation, tokened community exact-reference projection merged beneath personal/hash authority and above ordinary provider name fallback.
- Existing scan observations and media ownership must remain the only UAT and media paths.

### Ready for Planning

Research is complete. The planner can create at most eight dependency-ordered plans without introducing a parallel search, learning, media, or provider pipeline.
