# Phase 85: ZA Lerntransfer, reale GB-Befunde und Community-Lernwissen - Research

**Researched:** 2026-12-24
**Domain:** Conservative metadata-learning, console scan identity, and versioned community catalog exchange
**Confidence:** HIGH for current-code findings, MEDIUM for the proposed package extension

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- Learn reusable query transformations from explicit original-context to confirmed identity pairs. Preserve original identity signals. Derived queries are search inputs only, not equivalence assertions.
- Prefer hash identity, use bounded cached variants, and fail open for ambiguous, withdrawn, incomplete, or platform-incompatible evidence. Automatic matches and duplicate imports are not independent human training examples. Personal active confirmations override community proposals and a retraction immediately excludes its evidence.
- Preserve compatible independently confirmed provider links. Provider-specific replacement/retraction is narrow, explicit whole-ROM unmatch retracts the complete association, and migration must not revive revoked evidence.
- ScreenScraper must consider eligible ROM main files relative to the game directory, explicitly handle multiple candidates, retain platform/path boundaries, and distinguish non-game/utility/homebrew/unknown from a game or BIOS identity.
- Normalize diacritics and ASCII transliteration for queries, group compatible aliases without merging sequels/remakes/hacks/editions/platforms, keep cover candidates independent, respect explicit provider selection, and keep source conflicts/provenance actionable.
- Keep manual Hero/Logo/image choices, allow reproducible genuine animated media handling and bounded automatic selection only.
- Exchange declarative, versioned, reviewable evidence and local derived state, never executable models or foreign weights. Package only portable context, identity, provider IDs, aliases/variant signals, validity/provenance/revision/retraction/conflict data. Exclude ROM/user IDs, credentials, paths and media bytes.
- Reuse trust, staging, generation and rollback. Human-only official publishing remains manual. Import/update/rollback/revocation are idempotent and a community failure cannot remove personal mappings.
- Do not make a backup/destructive re-scan/release/deploy/public upload service. Before live UAT, do not add/run tests, browser checks, provider calls, database resets, or NAS writes. Use lint/typecheck/build/static compilation only.

### the agent's Discretion

- Select coherent module/schema/migration/cache/provider/UI locations from current conventions.
- Keep implementation at no more than eight dependency-ordered plans.

### Deferred Ideas (OUT OF SCOPE)

- Public contribution upload/distribution, accounts, and automatic official publication.
- Human-controlled backup, destructive cleanup, A/B/C measurement, live rollback validation, and post-acceptance tests.
</user_constraints>

## Project Constraints (from AGENTS.md and CLAUDE.md)

- Work only in the Linux canonical checkout and preserve unrelated work. [VERIFIED: AGENTS.md]
- Backend changes follow endpoint -> handler -> database/metadata adapter and migrations must support MariaDB, MySQL, and PostgreSQL. [VERIFIED: `.claude/skills/backend-development/SKILL.md`]
- API changes require generated frontend types and frontend typecheck. [VERIFIED: CLAUDE.md]
- Update responsible domain and architecture documentation with implementation. Production files target 500 logical lines, with a decomposition review before growing a legacy monolith. [VERIFIED: CLAUDE.md]
- No new tests or test-suite runs before human UAT for this job. Required pre-UAT evidence is lint/typecheck/build/static compilation only. No browser harness, external provider call, DB reset, NAS write, release, deployment, or public upload service. [VERIFIED: 85-CONTEXT.md]
- New visible frontend work belongs in `frontend/src/v2/`; components must use the established R primitives and generated API contract. [VERIFIED: CLAUDE.md]

## Summary

The existing learner is an evidence log plus derived exact-link, candidate-token, and small local-ranker projections. It already keeps raw rank separate from a probability, rebuilds derived state transactionally, and fails open if its state changes mid-decision. It does not learn or consume a transferable title-query transformation: `_learned_suggestion_title()` unconditionally returns `None`, so candidate ranking can never improve a provider lookup for a previously unseen name. [VERIFIED: `backend/handler/metadata/learning/{repository,scan_decision,candidates,features,ranker}.py`; `backend/handler/scan_metadata_{context,primary_providers,secondary_providers}.py`]

The confirmed GB hash failure is direct: `SSHandler.lookup_rom()` filters to `file.is_top_level`, then chooses a largest remaining file. Game-folder GB files therefore cannot reach `ScreenScraperService.get_game_info()` even when their stored checksums are present. The implementation must replace this with a platform-aware, relative-to-ROM-directory main-file policy that tries an explicitly bounded candidate sequence and treats a ScreenScraper `notgame` response as a terminal non-game result. [VERIFIED: `backend/handler/metadata/ss_handler.py`; `backend/handler/scan_metadata_context.py`]

The catalog already has strict JSON/package bounds, Pydantic `extra=forbid` models, Ed25519 official-package verification, staged immutable generations, activation/rollback, and a curation export boundary. V1 entries deliberately contain catalog data only, not learning events or full local mappings. Extend this contract declaratively rather than exporting ORM state or model coefficients. [VERIFIED: `backend/handler/metadata_catalog/{package,importer,exporter,curation}.py`; `backend/handler/database/metadata_catalog_handler.py`; `backend/models/metadata_catalog.py`]

**Primary recommendation:** add a portable evidence/identity sub-schema and rebuildable projections, then route only bounded, platform-qualified transformed query variants through the existing provider search path while retaining existing exact hash/provider-ID and manual-selection authorities.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|---|---|---|---|
| Confirmation/retraction lifecycle | Database/Storage | API/Backend | Immutable event data, active-state projection, idempotency, and migration are transactional persistence concerns. |
| Learned query variants | API/Backend | Database/Storage | The scan orchestrator consumes bounded derived evidence; provider adapters remain request executors. |
| GB main-ROM hash selection | API/Backend | Database/Storage | The SS handler owns provider eligibility, while `RomFile` owns persisted checksum/path facts. |
| Provider selection and provenance | API/Backend | Browser/Client | Backend must apply only explicit provider IDs; the v2 picker communicates selections and explains grouped sources. |
| Community package import/export | Database/Storage | API/Backend | Strict package validation and generation activation are existing persistence boundaries. |
| Catalog/learning operator display | Browser/Client | API/Backend | The UI shows source facts, release state and explicit actions from protected APIs. |
| Owned media/animated Hero selection | API/Backend | Database/Storage | Provider inventory and ownership/download happen server-side; selection uses persisted eligible media only. |

## Current-State Findings

### Learning lifecycle and scan integration

- `record_confirmation()` searches all active confirmations by `(platform_id, source_context)` and deactivates every different target. This is the confirmed cross-provider defect: a later LaunchBox confirmation can deactivate IGDB and ScreenScraper evidence for the same ROM context. [VERIFIED: `backend/handler/metadata/learning/repository.py`]
- The derived exact link table has a uniqueness constraint only on `(platform_id, source_context)`. Rebuild last-wins the active event into that table, so its schema also cannot represent concurrent provider-qualified links. Candidate projections themselves can retain provider-qualified rows, but their `event_id` uniqueness exposes duplicated confirmation records rather than a semantic independent-evidence key. [VERIFIED: `backend/models/metadata_learning.py`; `backend/handler/metadata/learning/{repository,candidates}.py`]
- The manual match path records each explicitly supplied provider field, but `finalize_manual_match()` invokes a best-effort PlayMatch suggestion after success. Scan/provider paths must be audited so an IGDB-derived `steam_id` does not bypass `confirmedProviders`; `createClassicMatchPayload()` correctly preserves an unconfirmed Steam field, therefore the reported `steam_id` needs a backend mutation/provenance trace rather than a UI hide. [VERIFIED: `backend/endpoints/roms/manual_match.py`; `frontend/src/v2/components/MatchRom/classicMatch.ts`; `backend/handler/metadata/{igdb_rom_builder,steam_merge}.py`]
- `ScanDecisionResolver` returns exact provider IDs or a suggestion/open decision. Primary and secondary provider fetchers use exact IDs, but deliberately stub `_learned_suggestion_title()` to `None`; this is the absent transfer path. [VERIFIED: `backend/handler/metadata/learning/scan_decision.py`; `backend/handler/scan_metadata_{primary,secondary}_providers.py`]
- `normalized_context()` uses ASCII-only token matching, while the ScreenScraper title search already uses `unidecode`. Query transformation should make a canonical normalized/transliterated display query plus guarded source-preserving variants, while features retain region/language/serial/edition/sequel conflict checks. [VERIFIED: `backend/handler/metadata/learning/features.py`; `backend/handler/metadata/ss_handler.py`]

### Scanner, aliases, provider search, and source quality

- `ScanType.UNMATCHED` is explicitly allowed through ScreenScraper and several primary/secondary lookup conditions. QUICK behavior is decided before providers in `prepare_scan_metadata_context`; Phase 85 must not repurpose QUICK to force the existing GB inventory through network lookup. [VERIFIED: `backend/handler/scan_metadata_context.py`; `backend/handler/scan_metadata_{primary,secondary}_providers.py`]
- `SSHandler.lookup_rom()` accepts only positive-size, top-level, extension-permitted files and chooses the largest. That rule is not safe for a captured GB game directory: it excludes the legitimate `.gb` member before hash lookup. [VERIFIED: `backend/handler/metadata/ss_handler.py`]
- Existing provider aliases are provider-native candidate text. SteamGridDB explicitly is not platform-aware and its automatic `get_details_by_names()` uses a high string-similarity threshold, so it must remain a media candidate rather than an identity authority for Mystic Quest-like platform conflicts. [VERIFIED: `backend/handler/metadata/sgdb_handler.py`]
- Provider media is origin-separated in `igdb_metadata.provider_media_inventories`; ScreenScraper and LaunchBox mapping preserve their actual origin. Descriptions already retain provider/language variants, and the architecture document says confirmed provider links are not universal truth. [VERIFIED: `backend/handler/metadata/{provider_media_projection,rom_media,ss_descriptions,steam_descriptions}.py`; `docs/BACKEND_ARCHITECTURE.md`]

### Media and animation

- SGDB retains native provider-media IDs and MIME metadata for heroes. Its normal media fetch requests animated heroes, but initial Hero choice sorts eligible owned media by database ID only. The right change is a deterministic candidate preference policy after actual owned-media publication, never a scan-triggered refresh and never replacement of manual intent. [VERIFIED: `backend/handler/metadata/sgdb_handler.py`; `backend/handler/metadata/owned_media_initialization.py`; `backend/handler/database/roms_media_auto_selection.py`]
- The existing media importer/download boundary determines actual MIME after retrieval. A plan must use a saved genuine animated fixture/owned media record for reproducibility rather than infer animation from filename alone. [VERIFIED: `backend/handler/metadata/provider_media_refresh.py`; `backend/models/rom/_owned_media.py`]

### Community-catalog boundary

- `CatalogEntryInput` is strict and bounded but has no learning field. `draft_to_export_entry()` serializes reviewed texts/scalars only and does not carry local ROM links, source filename context, learning events, provider-link confirmation state, or media bytes. [VERIFIED: `backend/handler/metadata_catalog/{package,curation,exporter}.py`]
- Imported entries can contain provider identifiers, and scan-time catalog linking only uses one unambiguous active provider identifier plus platform. This supports portable identity and fast relinking, but does not turn imported identifiers/aliases into personal confirmations. [VERIFIED: `backend/handler/database/metadata_catalog_handler.py`]
- Official imports already require a configured Ed25519 signature, package staging is inactive until explicit activation, delta imports materialize over an active generation, and rollback selects a complete prior generation. These boundaries can carry new declarative evidence while personal learning events live in a separate local layer. [VERIFIED: `backend/handler/metadata_catalog/{importer,trust}.py`; `backend/handler/database/metadata_catalog_handler.py`]

## Standard Stack

| Component | Use | Decision |
|---|---|---|
| Python stdlib `difflib.SequenceMatcher` | Existing lexical feature signal | Retain only as one bounded rank/query signal; Python documents its asymmetric junk heuristic, so do not turn it into identity truth. [CITED: https://docs.python.org/3/library/difflib.html] |
| `Unidecode` 1.3.x | Existing ASCII transliteration in SS and matching code | Reuse for query variants and comparable display aliases. No dependency change. [VERIFIED: `pyproject.toml`; `backend/handler/metadata/{ss_handler,ss_provider_selection}.py`] |
| Pydantic 2.11.x | Existing strict package DTO validation | Extend `CatalogEntryInput` through explicit bounded nested DTOs with `extra=forbid`, never arbitrary model blobs. [VERIFIED: `pyproject.toml`; `backend/handler/metadata_catalog/package.py`; CITED: https://docs.pydantic.dev/latest/concepts/models/] |
| Existing deterministic `LocalLearningRanker` | Small local, rebuildable ranking projection | Keep the model lightweight and uncalibrated. Do not add scikit-learn for a seven-feature, evidence-sparse local ranker. `LogisticRegression` is an established alternative but would add a heavyweight runtime dependency and does not itself satisfy calibration, provenance, or revocation requirements. [CITED: https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html] |

No new external package is recommended, so no package legitimacy audit is required. The planner must document the model comparison and state explicitly that rank values remain ordering values, not probabilities.

## Recommended Architecture Patterns

### Data flow

```text
explicit manual provider selection
  -> immutable personal confirmation/retraction event
  -> transactionally rebuilt personal projections ----\
                                                       -> bounded evidence merger
approved catalog package -> staged generation -> active community projection --/ 
  -> source context + platform + durable signals
  -> hash main-file candidates first
  -> exact provider ID, otherwise bounded transformed query variants
  -> provider response validates namespace/id/platform
  -> metadata/media application with per-field provenance
  -> explicit operator UI can confirm, retract, correct, or inspect conflict
```

### Pattern 1: Provider-qualified evidence, not one target per source context

Store source context, stable platform identity, provider namespace/ID, origin (`personal` or package release), revision, validity and retraction relationship. Materialize exact links per provider-qualified target. Personal active evidence wins during merging; a package record can suggest a query or identifier but cannot delete/retract personal evidence. A global unmatch is an explicit event type/scope, not an accidental side effect of saving one provider.

### Pattern 2: Bounded transformation grammar

Derive a small ordered set from one original context: original provider-safe title, diacritic/ASCII counterpart, and learned transformation only when its rule is supported by independent active contexts and preserves explicit sequel/edition/serial/region/language signals. Key cache entries by platform, source-context digest, learning/index version, provider, and bounded variant index. Stop at first validated hash/exact provider result, and do not fan out variants for every UI keystroke.

### Pattern 3: Explicit main-ROM candidate policy

Create a focused SS file-candidate helper. For conventional single-file cartridge platforms, admit direct ROMs and ROMs under the captured game folder when extension and path policy agree. Order deterministic candidates by direct game member, allowed extension, checksum completeness, and relative path, not raw size. Multiple eligible ROMs get bounded sequential hash attempts; a `notgame` result records non-game rather than falling through to a title match. Other platforms retain their existing top-level restrictions unless specifically mapped.

### Pattern 4: Package extension as optional declarative sections

Version the catalog schema. Add bounded `identity_links` and `learning_evidence` structures with explicit revision/tombstone/retraction/conflict fields, validation limits, and release provenance. Import them into generation-local tables/projections and materialize an active community evidence view only after activation. Export only rights-approved portable records. Provider references are references, not media bytes; later provider media download remains the ordinary provider policy.

### Pattern 5: Source fact ownership

Persist descriptions with source/provider/language provenance, expose conflicting variants rather than overwriting one provider with another, and make an explicit selected provider list authoritative in the update payload and backend mutation. Alias groups are presentation/search candidates and must not mutate stable provider IDs or cover/media origin.

## Do Not Hand-Roll

| Problem | Do not build | Use instead |
|---|---|---|
| Unicode transliteration | GB/Germany-only replacements or custom umlaut table | Existing `Unidecode`-based normalized query variant helper |
| Signed community package verification | Custom crypto/signature parser | Existing `verify_ed25519_signature`, manifest digest, strict parser, staging, and activation |
| Model exchange | Pickled foreign model/weights | Portable declarative evidence plus local deterministic rebuild |
| Image animation detection | URL suffix heuristic | Actual downloaded owned-media MIME/decoded fixture path and existing media publisher |
| Provider identity merge | Broad normalized-title equivalence | Provider namespace+native ID, platform qualification, hash evidence, and explicit human confirmation |
| provider request controls | New ad hoc scan loop | Existing scan lifecycle, cache/version gate, `UNMATCHED` path, and provider invocation observation |

## Common Pitfalls

1. **A new suggestion loop looks like learning but never changes provider lookup.** Wire transformed variants only at shared provider-search call sites and expose decision reasons/variant provenance in audit data. Exact IDs remain a separate fast path.
2. **Cross-provider confirmation becomes accidental replacement.** Make replacement/retraction target provider-qualified evidence, add migration rules based on active/retracted history, and rebuild from surviving events only.
3. **Duplicate imports inflate confidence.** Give imported evidence a stable package evidence key and group independence by source provenance/context, not event row count or ROM ID.
4. **Title normalization erases identity signals.** Preserve original context and compare explicit sequel, edition, serial, region and language before a transformed query can be used.
5. **A GB fix broadens nested-file lookup.** Keep platform extension, game-root relative path and bounded candidate count. Never use arbitrary nested largest file.
6. **Catalog import becomes implicit confirmation.** Community evidence may produce a lower-priority suggestion; it cannot overwrite active personal links or make an alias a human label.
7. **Animation changes manual media.** Select only when the Hero intent is still automatic-pending. Manual Hero/Logo/cover choices remain locked.
8. **Source descriptions are overwritten silently.** Preserve provider and locale provenance, expose conflicts as source facts, and separate textual choice from provider identity.

## Concrete Plan Modules and Dependencies

The scope fits in **seven** dependency-ordered plans, below the hard cap of eight. Plans intentionally omit new tests and test execution before UAT. Each plan includes focused code comments plus affected `docs/BACKEND_ARCHITECTURE.md`/catalog documentation updates.

| Plan | Wave | Depends on | Module and primary paths |
|---|---:|---|---|
| 85-01 | 1 | none | Evidence data contract and cross-provider lifecycle migration. `backend/models/metadata_learning.py`, new Alembic migration, `learning/repository.py`, `learning/{links,candidates}.py`, manual-match capture. Preserve real retractions and do not revive false history. |
| 85-02 | 2 | 85-01 | Bounded transferable transformation projection/ranker comparison and scan-consumer integration. `learning/{features,ranker,scan_decision}.py`, `scan_metadata_context.py`, `scan_metadata_{primary,secondary}_providers.py`. Query cache/version/audit reasons, diacritic variants, identity-signal gates. |
| 85-03 | 1 | none | ScreenScraper eligible main-file policy and safe multi-file hash lookup. New focused helper under `handler/metadata/`, `ss_handler.py`, scan file facts. Include non-game/utility/homebrew outcome contract and `UNMATCHED`, never QUICK forcing. |
| 85-04 | 2 | 85-02, 85-03 | Provider selection, compatible alias grouping, platform/source conflict presentation, and Steam-provenance fix. `endpoints/roms/manual_match.py`, update/mutation handlers, `scan_metadata_application.py`, match-search response/UI adapters, `frontend/src/v2/components/{MatchRom,Dialogs}`. Regenerate types only if response schema changes. |
| 85-05 | 2 | 85-01 | Community schema and generation-local import projection. `models/metadata_catalog.py`, migration, `metadata_catalog/{package,importer,resolution}.py`, database handler. Define portable identity/provider/evidence/retraction/conflict fields and idempotent activation/rollback semantics. |
| 85-06 | 3 | 85-02, 85-04, 85-05 | Catalog export/import and v2 operator surface. `metadata_catalog/{curation,exporter}.py`, endpoints/responses, database handler, catalog settings/admin v2 components/locales. Clearly state media-reference behavior and no publication service. |
| 85-07 | 3 | 85-03, 85-04 | Owned-media Hero candidate policy and source-provenance display completion. `metadata/{sgdb_handler,provider_media_projection,owned_media_initialization}.py`, media selection handler, v2 detail/media UI where needed. Genuine animated owned asset support, no reload on quick scan, preserve manual selections. |

## Required Documentation Deliverables

- Extend `docs/BACKEND_ARCHITECTURE.md` with the personal/community evidence precedence, provider-qualified retraction semantics, bounded scan variants, GB main-file policy, source provenance, and media download boundary. [VERIFIED: CLAUDE.md]
- Update `docs/METADATA_CATALOG.md` with schema versioning, portable field exclusions, trust/staging/generation behavior, idempotent rollback/revocation, no public publishing service, and explicit statement that packages do not carry media bytes or form a full backup. [VERIFIED: `docs/BACKEND_ARCHITECTURE.md`; `backend/handler/metadata_catalog/package.py`]

## Validation Architecture

Nyquist validation is enabled in `.planning/config.json`, but this job's locked pre-UAT rule forbids writing/running new tests. Plans must use static compilation, focused backend import/type checks, frontend typecheck/build and lint only. After human acceptance, the deferred test plan must cover the specified GB file matrix, no-provider-call fixtures/cassettes, unseen naming styles/platforms, lifecycle migration/retraction, catalog import/export/rollback, explicit-provider Steam regression, source conflict behavior, and animated media selection.

## Security Domain

| Area | Required control |
|---|---|
| Package input | Continue byte/count/depth bounds, UTF-8 strict parsing, duplicate-key rejection, `extra=forbid`, digest validation and signed official package checks. |
| Portable data | Explicit allow-list of portable fields. Reject local ROM/user IDs, file paths, account/credential values, executable model objects, and arbitrary JSON extensions. |
| Authorization | Keep protected catalog/learning routes and existing scope checks. |
| Provider/network | No external calls in this task's verification; runtime variants must use existing rate/selection boundaries and bounded attempt counts. |
| DB consistency | Perform event/retraction projection rebuild and generation activation in existing transactions. |

## Assumptions Log

| # | Claim | Risk if wrong |
|---|---|---|
| A1 | The reported Steam side effect is reachable in a backend update/enrichment path rather than the v2 payload composer. | The fix may need to include a different mutation owner discovered during implementation. |
| A2 | Existing catalog settings UI has an appropriate operator location for the new import/export/evidence state. | A small new v2 settings view/route may be necessary. |
| A3 | Existing owned-media persistence can retain a genuine animated image format from the relevant SGDB hero response. | The downloader/decoder may need a narrowly scoped media-format support change. |

## Sources

- [VERIFIED: codebase] `backend/handler/metadata/learning/*`, `backend/handler/scan_metadata_*`, `backend/handler/metadata/ss_handler.py`, `backend/handler/metadata/sgdb_handler.py`.
- [VERIFIED: codebase] `backend/handler/metadata_catalog/*`, `backend/handler/database/metadata_catalog_handler.py`, `backend/models/{metadata_learning,metadata_catalog}.py`.
- [CITED: Python documentation] https://docs.python.org/3/library/difflib.html.
- [CITED: scikit-learn documentation] https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html.
- [CITED: Pydantic documentation] https://docs.pydantic.dev/latest/concepts/models/.

## Open Questions

1. Which exact backend mutation assigns the unselected `steam_id=2198980` after the otherwise correct v2 payload? The plan must trace the write/provenance chain before changing behavior.
2. Which supported animated MIME types survive the existing provider-download/image processing path? Implementation must determine it from a saved genuine media asset without an external lookup.
3. The named 52-entry mapping and root-UAT files are absent from this checkout, as already recorded in context. Implementation must not invent fixtures or claim a local backup.
