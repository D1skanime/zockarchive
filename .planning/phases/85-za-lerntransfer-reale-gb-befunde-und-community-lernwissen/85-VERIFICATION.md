---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
verified: 2026-12-24T17:30:00Z
status: passed
score: 21/21 must-haves verified
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 20/21
  gaps_closed:
    - "A verified package can stage portable stable identities, provider links, and declarative learning evidence without ROM/user IDs, private paths, credentials, media bytes, or executable models."
  gaps_remaining: []
  regressions: []
---

# Phase 85: ZA Lerntransfer, reale GB-Befunde und Community-Lernwissen Verification Report

**Phase Goal:** Confirmed personal corrections and approved community evidence improve safe metadata lookup for genuinely unseen names while preserving provider-qualified evidence, hash and platform boundaries, source provenance, and revocation.
**Verified:** 2026-12-24T17:30:00Z
**Status:** passed
**Re-verification:** Yes, after quick gap closure

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Compatible manual provider links coexist. | VERIFIED | `MetadataLearningLink` is unique by platform, context, provider and provider ID; `record_confirmation()` only retracts a different target of the same provider. |
| 2 | Targeted replacement differs from whole-ROM withdrawal and withdrawn history cannot reappear. | VERIFIED | `retract_link()` scopes by provider target; `retract_context()` explicitly collects all active context confirmations; `_rebuild()` reads active confirmations only. |
| 3 | Confirmed evidence yields bounded lookup variants for unseen names without title-equivalence assertions. | VERIFIED | `ScanDecisionResolver._query_variants()` emits at most original, transliteration, and one independently-supported transformed title; `LearnedQueryVariant` is documented as lookup-only. |
| 4 | Exact/hash paths remain authoritative and uncertain evidence fails open. | VERIFIED | Exact provider IDs are handled before variant loops; state/community token changes return `OPEN`; variant loops are `UNMATCHED` only. |
| 5 | Ranks are not probabilities. | VERIFIED | `LocalLearningRanker` and architecture documentation explicitly retain rank as non-calibrated ordering. |
| 6 | A folder-contained GB/GBC/GBA cartridge can reach bounded ScreenScraper hash lookup. | VERIFIED | `select_ss_main_file_candidates()` admits only direct eligible cartridge members and `SSHandler.lookup_rom()` attempts them sequentially with stored checksum facts. |
| 7 | Direct, multi-candidate, no-checksum and non-game outcomes remain bounded. | VERIFIED | Candidate list is capped at four and deterministically sorted; `notgame` returns terminal non-game evidence; no candidate returns an empty result. |
| 8 | Other-platform nested manuals, OSTs and arbitrary files do not become hash candidates by size. | VERIFIED | Unmapped platforms retain `is_top_level` plus extension policy; folder members are opt-in only for GB family and no size sort remains. |
| 9 | Only selected manual providers can persist provider IDs. | VERIFIED | `build_igdb_rom()` no longer returns IGDB-derived `steam_id`; manual confirmation capture filters submitted provider fields. |
| 10 | Alias/source presentation preserves provider, platform and media distinctions. | VERIFIED | Match list/grid display provider namespaces and IDs, platform ID, and independent ScreenScraper/Steam descriptions; result adapter does not select one as universal when both exist. |
| 11 | Community packages accept only portable declarative learning facts. | VERIFIED | `CatalogLearningEvidenceInput` validates every portable free-text value before staging. Its shared predicate rejects absolute POSIX, drive-qualified Windows, and standard two-backslash UNC prefixes; importer and local curation both use this DTO boundary. |
| 12 | Community evidence is generation-local, revisioned, retractable and cannot delete personal mappings. | VERIFIED | Generation-local tables, active snapshot filtering, generation projection versions, and no personal-event mutation exist in catalog importer/resolver paths. |
| 13 | Community evidence is a lower-priority suggestion, not imported confirmation. | VERIFIED | `LearningEvidenceMerger` consumes read-only snapshot data after personal evidence and `rom_resolution.py` only exposes suggestions. |
| 14 | Operators can export/review portable facts without a backup or public distribution claim. | VERIFIED | Curation positive-list export uses schema 2; settings views and `METADATA_CATALOG.md` state media/reference, staging, publication and backup limits. |
| 15 | Automatic Hero selection prefers owned genuine animation only while automatic selection is pending. | VERIFIED | Owned-media initialization prefers multi-frame decoded images or validated Hero WebM after publication; the existing selection state gate owns pending/manual behavior. |
| 16 | Manual media intent and QUICK-scan media bounds remain preserved. | VERIFIED | The preference only changes initial owned-media ordering; no provider refresh call was introduced and architecture docs retain manual/QUICK guards. |
| 17 | Provider/media provenance stays inspectable rather than becoming identity proof. | VERIFIED | `MediaTab.vue`, match result surfaces, and architecture docs keep origin/source description separate from identity. |

**Score:** 21/21 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `backend/models/metadata_learning.py` | Provider-qualified evidence contract | VERIFIED | Provider-qualified link uniqueness is present. |
| `backend/handler/metadata/learning/{repository,evidence_merge,scan_decision}.py` | Narrow lifecycle, precedence, bounded variants | VERIFIED | Wired into scan context and provider consumers. |
| `backend/handler/metadata/ss_main_file_candidates.py` | Platform-scoped main-file policy | VERIFIED | Called by `SSHandler.lookup_rom()`. |
| `backend/handler/metadata_catalog/package.py` | Strict portable schema-2 DTO boundary | VERIFIED | Shared DTO validation rejects POSIX, drive-qualified Windows, and standard UNC path prefixes before staging or export. |
| `backend/handler/metadata_catalog/{importer,rom_resolution}.py` | Generation-local staging and read-only suggestions | VERIFIED | Importer materializes generation data; resolver feeds merger snapshot only. |
| `backend/handler/metadata/owned_media_initialization.py` | Deterministic local animation preference | VERIFIED | Policy uses owned media and local decoder/MIME evidence. |
| `frontend/src/v2/components/{Settings/MetadataCatalogGenerations,GameDetails/MediaTab}.vue` | Existing protected review/provenance surfaces | VERIFIED | Both are imported by existing v2 views and consume existing data contracts. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `manual_match.py` | learning repository | Explicit selected provider fields | WIRED | The endpoint passes selected fields into independent confirmation capture. |
| `scan_decision.py` | primary/secondary provider consumers | Ordered `variants_for(provider)` loops | WIRED | Queries are limited to `UNMATCHED`; exact IDs are resolved first. |
| `ss_handler.py` | `ss_main_file_candidates.py` | Candidate selection before hash calls | WIRED | `lookup_rom()` iterates the helper result and stops on game/notgame outcome. |
| `rom_resolution.py` | `evidence_merge.py` | Read-only active generation snapshot | WIRED | Merger calls `get_active_community_evidence_snapshot()` and keys cache tokens from it. |
| catalog importer | catalog models | Inactive generation materialization | WIRED | `_materialize_entry()` writes only generation-local identity/evidence rows. |
| owned-media initialization | automatic selection | Post-publication initial ordering | WIRED | Existing initial selection receives the hero ordering after owned media exists. |

### Data-Flow Trace

| Artifact | Data variable | Source | Produces real data | Status |
| --- | --- | --- | --- | --- |
| Learned query decision | `query_variants` | Active personal candidates plus read-only active community snapshot | DB-backed projections | FLOWING, statically traced |
| ScreenScraper lookup | candidate `RomFile` checksums | Existing captured scan file facts | Persisted ROM file fields | FLOWING, statically traced |
| Catalog evidence | `CatalogCommunityEvidenceSuggestion` | Active generation and qualified provider/platform filters | Generation-local DB rows | FLOWING, with DTO-level portable-input rejection before staging |
| v2 catalog/media surfaces | existing settings/detail props and stores | Existing generated/frozen response contracts | Existing API/store paths | FLOWING, statically traced |

### Requirements Coverage

| Requirement | Source Plan | Status | Evidence |
| --- | --- | --- | --- |
| `LRN-01` | 85-01 | SATISFIED | Provider-qualified lifecycle and rebuild implementation. |
| `LRN-02` | 85-02, 85-06 | SATISFIED | Conservative variants and operator contract wiring. |
| `GB-01` | 85-03, 85-04 | SATISFIED | Bounded GB hash candidate policy and provider provenance handling. |
| `META-01` | 85-04, 85-06, 85-07 | SATISFIED | Explicit provider mutation and source/media provenance. |
| `CAT-01` | 85-05, 85-06 | SATISFIED | Community package DTO rejects private POSIX, drive-qualified Windows, and standard UNC paths before importer staging. |
| `MEDIA-01` | 85-07 | SATISFIED | Owned-media-only animated Hero preference preserves manual state. |
| `DOC-01` | 85-01 through 85-07 | SATISFIED | Documentation and the now-shared DTO portability boundary align. |

`LRN-01`, `LRN-02`, `GB-01`, and `META-01` are phase-declared IDs but do not have standalone entries in `.planning/REQUIREMENTS.md`; this is a planning traceability warning, not a separate product-code gap.

### Anti-Patterns Found

No blocker debt markers (`TBD`, `FIXME`, or `XXX`) were found in the changed production source. Existing locale placeholder strings and pre-existing filename-placeholder handling are not stubs. Changed locale JSON files are data files and excluded from the production-code size rule.

### Static-Evidence Boundary and Live UAT

No tests, test suites, browser actions, runtime services, providers, database, Docker, NAS, or deployment actions were run for this verification, as required. Existing summaries record successful focused compile/lint/typecheck/build checks, but those claims were not rerun here.

After the path-validation gap is fixed, live UAT still needs to establish behavior that static inspection cannot prove: held-out and multi-platform learning transfer quality/request counts, actual NAS GB hash lookup and Datenlogger non-game behavior, provider-source conflict correction, catalog activation/rollback/revocation against real data, and a genuine published animated Hero alongside manual Hero and manual-clear preservation.

### Gaps Summary

No unresolved static technical gap remains. The shared schema-2 DTO is the sole portability boundary for direct imports and local curation, and its current prefix patterns cover absolute POSIX paths, Windows drive paths with a separator, and standard two-backslash UNC paths.

---

_Verified: 2026-12-24T17:30:00Z_
_Verifier: the agent (gsd-verifier)_
