---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
verified: 2026-12-24T21:50:00Z
status: passed
score: 21/21 must-haves verified
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 21/21
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 85: ZA Lerntransfer, reale GB-Befunde und Community-Lernwissen Verification Report

**Phase Goal:** Confirmed personal corrections and approved community evidence improve safe metadata lookup for genuinely unseen names while preserving provider-qualified evidence, hash and platform boundaries, source provenance, and revocation.
**Verified:** 2026-12-24T21:50:00Z
**Status:** passed
**Re-verification:** Yes, after tombstone-only withdrawal DTO update

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Compatible manual provider links coexist. | VERIFIED | `MetadataLearningLink` is unique by platform, context, provider and provider ID; `record_confirmation()` only retracts a different target of the same provider. |
| 2 | Targeted replacement differs from whole-ROM withdrawal and withdrawn history cannot reappear. | VERIFIED | The schema permits `retracted_evidence_key` only on `tombstoned` evidence. Read paths independently restrict local and package-independent suppression to active-generation tombstones; `conflicted` records stay excluded from suggestions but cannot suppress active evidence. |
| 3 | Confirmed evidence yields bounded lookup variants for unseen names without title-equivalence assertions. | VERIFIED | `ScanDecisionResolver._query_variants()` emits at most original, transliteration, and one independently-supported transformed title; `LearnedQueryVariant` is documented as lookup-only. |
| 4 | Exact/hash paths remain authoritative and uncertain evidence fails open. | VERIFIED | Exact provider IDs are handled before variant loops; state/community token changes return `OPEN`; variant loops are `UNMATCHED` only. |
| 5 | Ranks are not probabilities. | VERIFIED | `LocalLearningRanker` and architecture documentation explicitly retain rank as non-calibrated ordering. |
| 6 | A folder-contained GB/GBC/GBA cartridge can reach bounded ScreenScraper hash lookup. | VERIFIED | `select_ss_main_file_candidates()` admits only direct eligible cartridge members and `SSHandler.lookup_rom()` attempts them sequentially with stored checksum facts. |
| 7 | Direct, multi-candidate, no-checksum and non-game outcomes remain bounded. | VERIFIED | Candidate list is capped at four and deterministically sorted; `notgame` returns terminal non-game evidence; no candidate returns an empty result. |
| 8 | Other-platform nested manuals, OSTs and arbitrary files do not become hash candidates by size. | VERIFIED | Unmapped platforms retain `is_top_level` plus extension policy; folder members are opt-in only for GB family and no size sort remains. |
| 9 | Only selected manual providers can persist provider IDs. | VERIFIED | `build_igdb_rom()` no longer returns IGDB-derived `steam_id`; manual confirmation capture filters submitted provider fields. |
| 10 | Alias/source presentation preserves provider, platform and media distinctions. | VERIFIED | Match list/grid display provider namespaces and IDs, platform ID, and independent ScreenScraper/Steam descriptions; result adapter does not select one as universal when both exist. |
| 11 | Community packages accept only portable declarative learning facts. | VERIFIED | `CatalogLearningEvidenceInput` validates every portable free-text value before staging. Its shared predicate rejects absolute POSIX, drive-qualified Windows, and standard two-backslash UNC prefixes; importer and local curation both use this DTO boundary. |
| 12 | Community evidence is generation-local, revisioned, retractable and cannot delete personal mappings. | VERIFIED | Generation-local tables and package-scoped stable keys remain intact. Active withdrawals add only an in-memory upstream-key suppression set; no personal-event mutation exists in catalog importer/resolver paths. |
| 13 | Community evidence is a lower-priority suggestion, not imported confirmation. | VERIFIED | `LearningEvidenceMerger` consumes read-only snapshot data after personal evidence and `rom_resolution.py` only exposes suggestions. Cross-package copies are grouped by the upstream-observation independence key, not their package key. |
| 14 | Operators can export/review portable facts without a backup or public distribution claim. | VERIFIED | Curation positive-list export uses schema 2; settings views and `METADATA_CATALOG.md` state media/reference, staging, publication and backup limits. |
| 15 | Automatic Hero selection prefers owned genuine animation only while automatic selection is pending. | VERIFIED | Owned-media initialization prefers multi-frame decoded images or validated Hero WebM after publication; the existing selection state gate owns pending/manual behavior. |
| 16 | Manual media intent and QUICK-scan media bounds remain preserved. | VERIFIED | The preference only changes initial owned-media ordering; no provider refresh call was introduced and architecture docs retain manual/QUICK guards. |
| 17 | Provider/media provenance stays inspectable rather than becoming identity proof. | VERIFIED | `MediaTab.vue`, match result surfaces, and architecture docs keep origin/source description separate from identity. |
| 18 | Equivalent provider spellings or copied upstream observations cannot manufacture independent community support. | VERIFIED | `stable_evidence_key()` canonicalizes provider aliases within one package; `community_evidence_independence_key()` deliberately excludes package namespace while retaining upstream provenance, and `LearningEvidenceMerger` groups by that key before the two-independent-evidence transformation guard runs. |

**Score:** 21/21 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `backend/models/metadata_learning.py` | Provider-qualified evidence contract | VERIFIED | Provider-qualified link uniqueness is present. |
| `backend/handler/metadata/learning/{repository,evidence_merge,scan_decision}.py` | Narrow lifecycle, precedence, bounded variants | VERIFIED | The merger groups identical upstream observations across packages before `scan_decision.py` counts independent support; release/version tokens remain collected per active package. |
| `backend/handler/metadata/ss_main_file_candidates.py` | Platform-scoped main-file policy | VERIFIED | Called by `SSHandler.lookup_rom()`. |
| `backend/handler/metadata_catalog/package.py` | Strict portable schema-2 DTO boundary and semantic evidence key | VERIFIED | Shared DTO validation rejects private paths and canonicalizes provider aliases in the semantic key before duplicate validation. |
| `backend/handler/metadata_catalog/{importer,rom_resolution,community_retractions}.py` | Generation-local staging and read-only suggestions | VERIFIED | Staging retains supplied namespace/provenance and package-scoped stable keys. The read path derives local/global suppression only from semantically valid active-generation tombstones; conflicted rows remain excluded by the active-suggestion query. |
| `backend/handler/metadata/owned_media_initialization.py` | Deterministic local animation preference | VERIFIED | Policy uses owned media and local decoder/MIME evidence. |
| `frontend/src/v2/components/{Settings/MetadataCatalogGenerations,GameDetails/MediaTab}.vue` | Existing protected review/provenance surfaces | VERIFIED | Both are imported by existing v2 views and consume existing data contracts. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `manual_match.py` | learning repository | Explicit selected provider fields | WIRED | The endpoint passes selected fields into independent confirmation capture. |
| `scan_decision.py` | primary/secondary provider consumers | Ordered `variants_for(provider)` loops | WIRED | Queries are limited to `UNMATCHED`; exact IDs are resolved first. |
| `ss_handler.py` | `ss_main_file_candidates.py` | Candidate selection before hash calls | WIRED | `lookup_rom()` iterates the helper result and stops on game/notgame outcome. |
| `community_retractions.py` | `rom_resolution.py` → `evidence_merge.py` | One tombstone-only withdrawal-key snapshot reused for every package/provider read | WIRED | The merger loads only semantically valid active-generation tombstone keys once; each resolver snapshot rejects local/legacy or matching cross-package upstream keys before supplying suggestions. |
| catalog importer | catalog models | Inactive generation materialization | WIRED | `_materialize_entry()` writes only generation-local identity/evidence rows. |
| owned-media initialization | automatic selection | Post-publication initial ordering | WIRED | Existing initial selection receives the hero ordering after owned media exists. |

### Data-Flow Trace

| Artifact | Data variable | Source | Produces real data | Status |
| --- | --- | --- | --- | --- |
| Learned query decision | `query_variants` | Active personal candidates plus read-only active community snapshot | DB-backed projections | FLOWING, statically traced |
| ScreenScraper lookup | candidate `RomFile` checksums | Existing captured scan file facts | Persisted ROM file fields | FLOWING, statically traced |
| Catalog evidence | `CatalogCommunityEvidenceSuggestion` | Active generation and qualified provider/platform filters | Generation-local DB rows | FLOWING, statically traced: only active-generation tombstones are converted to upstream keys after package-local semantic-key validation; conflicted rows are neither suggestions nor suppressors. Malformed provenance fails closed only for that community flow. |
| v2 catalog/media surfaces | existing settings/detail props and stores | Existing generated/frozen response contracts | Existing API/store paths | FLOWING, statically traced |

### Requirements Coverage

| Requirement | Source Plan | Status | Evidence |
| --- | --- | --- | --- |
| `LRN-01` | 85-01 | SATISFIED | Personal lifecycle remains narrow; only active, semantically valid community tombstones cover historical ScreenScraper spellings and upstream-identical active package copies without restoring withdrawn evidence. |
| `LRN-02` | 85-02, 85-06 | SATISFIED | Equivalent ScreenScraper spellings collapse within a package, while copied records with matching upstream provenance collapse across package namespaces before the transformation guard counts independence. |
| `GB-01` | 85-03, 85-04 | SATISFIED | Bounded GB hash candidate policy and provider provenance handling. |
| `META-01` | 85-04, 85-06, 85-07 | SATISFIED | Explicit provider mutation and source/media provenance. |
| `CAT-01` | 85-05, 85-06 | SATISFIED | Portable package validation, canonical duplicate prevention, and read-time compatibility with historical alias withdrawal hashes are enforced. |
| `MEDIA-01` | 85-07 | SATISFIED | Owned-media-only animated Hero preference preserves manual state. |
| `DOC-01` | 85-01 through 85-07 | SATISFIED | Documentation and the now-shared DTO portability boundary align. |

`LRN-01`, `LRN-02`, `GB-01`, and `META-01` are phase-declared IDs but do not have standalone entries in `.planning/REQUIREMENTS.md`; this is a planning traceability warning, not a separate product-code gap.

### Anti-Patterns Found

No blocker debt markers (`TBD`, `FIXME`, or `XXX`) were found in the changed production source. Existing locale placeholder strings and pre-existing filename-placeholder handling are not stubs. Changed locale JSON files are data files and excluded from the production-code size rule.

### Static-Evidence Boundary and Live UAT

No tests, test suites, browser actions, runtime services, providers, database, Docker, NAS, or deployment actions were run for this verification, as required. Existing summaries record successful focused compile/lint/typecheck/build checks, but those claims were not rerun here.

Live UAT still needs to establish behavior that static inspection cannot prove: held-out and multi-platform learning transfer quality/request counts, actual NAS GB hash lookup and Datenlogger non-game behavior, provider-source conflict correction, catalog activation/rollback/revocation against real data, and a genuine published animated Hero alongside manual Hero and manual-clear preservation.

### Re-verification Result

The prior alias-withdrawal gap remains closed. `stable_evidence_key()` uses the canonical scan-provider namespace, so a newly submitted pair of otherwise identical `ss` and `screenscraper` evidence records receives the same key and package validation rejects it as duplicate evidence. At read time the community-retraction policy first checks that canonical key, then maps the stored spelling to its canonical provider and derives legacy hashes for every historical spelling consumed by that provider. For ScreenScraper this deterministically includes both `ss` and `screenscraper`: either old withdrawal spelling therefore suppresses later evidence using either raw spelling. The schema now also rejects `retracted_evidence_key` for both `active` and `conflicted` inputs, so only a tombstone can enter either withdrawal path.

Cross-package correlation and withdrawal are now separately correct. `community_evidence_independence_key()` is derived from stable identity/provider/context/upstream-provenance/revision facts with a fixed domain tag, deliberately excluding the package namespace. Thus byte-for-byte equivalent upstream evidence staged by differently named packages receives one merger key and cannot satisfy the two-independent-evidence transformation threshold by duplication. `get_active_community_retraction_independence_keys()` admits a withdrawal into that set only when an active-generation `tombstoned` record's stored package-local withdrawal key aliases its own semantic evidence key (including legacy provider aliases). That set is computed before every package snapshot: an active tombstone therefore suppresses every identical active package copy, including a copy imported later. The resolver's local withdrawal set has the same tombstone restriction. A `conflicted` record is excluded from active suggestions but omitted from both suppression sets, so it cannot withdraw an otherwise active observation. Distinct provider/id, identity, context, provenance or revision creates a different key and is not collapsed. The package namespace remains in `stable_evidence_key()` and only active generations contribute, so activation, rollback and local lifecycle stay independent. Missing or malformed provenance is caught during this read-only community path and causes a candidate/retraction projection to fail closed without changing personal evidence, imported provenance or catalog rows.

---

_Verified: 2026-12-24T21:50:00Z_
_Verifier: the agent (gsd-verifier)_
