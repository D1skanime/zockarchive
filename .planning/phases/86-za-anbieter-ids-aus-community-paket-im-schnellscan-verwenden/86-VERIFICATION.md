---
phase: 86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden
verified: 2026-12-26T14:05:00Z
status: gaps_found
score: 10/13 must-haves verified
overrides_applied: 0
gaps:
  - truth: "New unassigned Game Boy ROMs can conservatively use active approved Community provider references from the supplied package."
    status: failed
    reason: "The scan source remains the complete filesystem name, while the imported package carries structured original_context fields. The new projection serializes only those fields and compares the two strings with case and whitespace normalization only. No conversion at the scan boundary can make the supplied package contexts equal the scanned ROM filenames, so an exact Community target cannot be produced for the intended GB input."
    artifacts:
      - path: backend/handler/metadata_catalog/community_evidence_projection.py
        issue: "_canonical_original_context() joins structured title/region/language/serial/edition/sequel values, then line 280 requires equality with the raw scanner string."
      - path: backend/handler/scan_metadata_context.py
        issue: "The resolver receives original_source_context(fs_name, fs_name_no_tags), whose primary value is the unchanged fs_name."
      - path: backend/handler/metadata/learning/features.py
        issue: "original_source_context() returns fs_name before fs_name_no_tags and performs no compatible protected-signal parsing."
    missing:
      - "One conservative shared canonicalization or structured comparison that preserves title, region, language, serial, edition, and sequel while aligning the imported package's original_context with the scan source format."
      - "Focused post-approval coverage for a real package-shaped Game Boy filename/context pair, including a protected-signal mismatch that remains OPEN."
  - truth: "Scan-operation output can identify decision origin, provider calls, results, media outcome and open/failure reason without sensitive values."
    status: failed
    reason: "The checkpoint stores only decision_origin, open_reason, and selected_target. It has no media-outcome field. The public ScanOperationItemResult and item_facts projection do not expose decision attribution at all, so later UAT cannot retrieve the required per-title Community origin or selected target from the normal operation output."
    artifacts:
      - path: backend/handler/scan_metadata_result.py
        issue: "record_scan_decision_attribution() and _decision_attribution() create no media outcome, and record_provider_result() writes attribution only into private checkpoint JSON."
      - path: backend/endpoints/responses/scan_operations.py
        issue: "ScanOperationItemResult has no bounded decision-attribution or media-outcome field."
      - path: backend/handler/scan_inventory_status.py
        issue: "item_facts() projects inventory and provider_execution only, not decision_attribution."
    missing:
      - "A bounded, URL-free, public operation-result representation for Community decision origin, selected provider target, open/failure reason, and the existing media publication outcome."
      - "Preservation of the fields in completed attempt views so the later isolated UAT can report them per title."
---

# Phase 86: Community Provider IDs in Quick Scan Verification Report

**Phase Goal:** New unassigned Game Boy ROMs can conservatively use active, approved Community provider references through the existing validated provider and bounded media lifecycle, while ambiguous, revoked, unsupported, conflicting, or provider-failing evidence remains an attributable open outcome.

**Verified:** 2026-12-26T14:05:00Z

**Status:** gaps_found

**Re-verification:** No, initial verification.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Active, valid, non-retracted Community evidence can supply a package-backed target to an unassigned GB scan. | FAILED | Raw `fs_name` is compared to a serialized structured package context with no compatible canonicalization. The supplied package contexts are objects and their title field has no ROM-file suffix. |
| 2 | Community input resolves exactly only when protected identity facts corroborate one provider target. | FAILED | The projection has conservative lifecycle/provider/identity guards, but its entry condition cannot match the actual package/scanner context shapes. |
| 3 | Community provenance is read-only and cannot create personal learning or a direct assignment. | VERIFIED | `community_evidence_projection.py` returns a frozen projection; `evidence_merge.py` is read-only; no Phase-86 diff writes learning, ROM, or catalog tables. |
| 4 | Personal exact links and exact-hash authority take precedence over Community evidence. | VERIFIED | `scan_decision.py` resolves personal provider-qualified exact links before calling `_community_exact_target()`. |
| 5 | Ambiguous, revoked, conflicting, unsupported, or token-changing Community data stays fail-open. | VERIFIED | Active-state, retraction, target-uniqueness, provider normalization, and double-snapshot token checks are present in the projection/resolver path. |
| 6 | A Community exact target uses an enabled, platform-supported existing provider adapter and is response-validated before application. | VERIFIED | Existing `get_rom_by_id()` branches call `learned_provider_result_is_valid()`, which requires EXACT level, matching platform, and matching returned provider ID. |
| 7 | Provider mismatch, failure, and HTTP 403 remain explicit failures, not inferred success. | VERIFIED | Failed exact lookups return empty typed values before normal fallback for Community LaunchBox; `classify_provider_failure()` maps 403 to `metadata_provider_forbidden`. |
| 8 | Media remains in the existing bounded post-validation ownership lifecycle. | VERIFIED | No Community media downloader or direct media write was added. Existing scan finalization and owned-media publication remain the only media path. |
| 9 | UAT operation output exposes origin, selected target, provider result, media outcome, and open/failure reason without sensitive values. | FAILED | New checkpoint data has no media outcome and is not included in the public item response/projection. |
| 10 | Architecture documentation describes the single precedence, validation, and media-owner lifecycle. | VERIFIED | `docs/BACKEND_ARCHITECTURE.md` and `docs/METADATA_CATALOG.md` document the boundary and no-parallel-pipeline rule. |
| 11 | Operators are told that Community references are neither direct assignments nor media payloads. | VERIFIED | Both updated documents state that constraint and retain provider validation. |
| 12 | The later isolated UAT contract is documented without executing it. | VERIFIED | `docs/METADATA_CATALOG.md` specifies isolation, no-Community comparison, data logger, and separate ScreenScraper 403 reporting. |
| 13 | Pre-UAT work introduced no tests, browser/UAT harness, provider call, runtime, Docker/Portainer, DB, or NAS activity. | VERIFIED | Phase diff contains no test/harness files; artifacts and commits record static-only work. This verifier ran read-only source inspection only. |

**Score:** 10/13 truths verified.

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `backend/handler/metadata_catalog/community_evidence_projection.py` | Tokened, fail-closed exact projection | PARTIAL | Lifecycle checks are substantive, but raw/structured context equality blocks intended package adoption. |
| `backend/handler/metadata/learning/evidence_merge.py` | Read-only, personal-over-Community merger | VERIFIED | Exact reference and token state are carried without writes. |
| `backend/handler/metadata/learning/scan_decision.py` | Ordered Community decision policy | PARTIAL | Precedence and provider qualification are wired, but the upstream projection cannot produce the intended input target. |
| `backend/handler/scan_metadata_primary_providers.py` | Existing exact-ID provider branch | VERIFIED | IGDB/Moby exact paths retain existing validation. |
| `backend/handler/scan_metadata_secondary_providers.py` | Existing secondary exact-ID branch | VERIFIED | ScreenScraper and LaunchBox use existing branches, with Community LaunchBox miss fail-closed. |
| `backend/handler/scan_metadata_result.py` | Safe reporting | PARTIAL | URL-free checkpoint attribution exists, but media outcome is absent. |
| `backend/handler/scan_operation_projection.py` | Reportable operation attribution | FAILED | Uses attribution only as a visibility predicate; it does not project it into the response. |
| `docs/BACKEND_ARCHITECTURE.md` | Lifecycle documentation | VERIFIED | Substantive and aligned with intended ownership boundaries. |
| `docs/METADATA_CATALOG.md` | Portable-reference and deferred-UAT contract | VERIFIED | Documents isolation and future evidence requirements. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| Community projection | Evidence merger | generation/projection/validity tokens | WIRED | `LearningEvidenceMerger._community_exact_reference()` invokes the active-generation projection and includes its tokens. |
| Resolver | Evidence merger | re-read before consume | WIRED | `ScanDecisionResolver.resolve()` takes two snapshots and fails open on token change. |
| Primary/secondary providers | Normal application | `get_rom_by_id()` plus `learned_provider_result_is_valid()` | WIRED | Existing result-validation gate checks requested provider ID and platform before application. |
| Provider result | Operation projection | checkpoint attribution | PARTIAL | Checkpoint is written, but `ScanOperationItemResult` does not expose its attribution or any media outcome. |

### Data-Flow Trace

| Artifact | Data variable | Source | Produces real data | Status |
| --- | --- | --- | --- | --- |
| Community exact projection | `canonical_context` | Raw scanner `fs_name` | No compatible package-shaped identity value | DISCONNECTED |
| Provider exact-ID branch | `learned_id` | `ScanDecision.exact_target_for()` | Yes when an EXACT decision exists | FLOWING, unreachable for the supplied package due to the preceding gap |
| Operation result | `decision_attribution` | `ScanOperationItem.checkpoint` | Stored only internally; absent from public response | HOLLOW |

### Behavioral Spot-Checks

SKIPPED. This job's pre-UAT contract forbids tests, runtime execution, browser/UAT harnesses, provider calls, database/NAS access, Docker, and Portainer. Verification used static code and diff inspection only.

### Probe Execution

SKIPPED. Phase 86 declares no probe and its validation contract is static-only before human UAT.

### Requirements Coverage

| Requirement | Source Plan | Status | Evidence |
| --- | --- | --- | --- |
| LRN-01, LRN-02, GB-01 | 86-01, 86-02 | BLOCKED | Read-only precedence policy exists, but the supplied structured Community context cannot reach the resolver's EXACT outcome. |
| META-01, CAT-01, MEDIA-01 | 86-03 | PARTIAL | Provider validation and existing media ownership are retained; required per-title operation attribution/media outcome is not reportable. |
| DOC-01 | 86-04 | SATISFIED | Architecture and catalog documentation were updated with a deferred isolated-UAT contract. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- |
| `backend/handler/metadata_catalog/community_evidence_projection.py` | 280 | Incompatible raw-string equality at an identity boundary | BLOCKER | Makes the package-backed Community exact-reference path unreachable for the intended ROM input. |
| `backend/handler/scan_metadata_result.py` | 45-78, 206-211 | Checkpoint-only attribution without media field | BLOCKER | Cannot provide required UAT evidence. |
| `backend/endpoints/responses/scan_operations.py` | `ScanOperationItemResult` | Missing bounded attribution result fields | BLOCKER | Existing operation output cannot expose the required data. |

No `TBD`, `FIXME`, or `XXX` debt marker was introduced in the Phase-86 production or documentation diff. No parallel provider client, media pipeline, direct ROM-ID assignment, personal-learning write, test, or runtime harness was added.

### Gaps Summary

The fail-open guards, existing provider validation, 403 classification, and bounded media ownership reuse are substantive. The phase still misses its product goal because the actual structured Community evidence cannot be compared to the scanner's raw filename context, so it cannot nominate an exact provider fetch for the supplied Game Boy data. Separately, later UAT lacks the promised per-title result representation for Community attribution and media outcome. Both gaps are in this phase's stated scope and are not explicitly deferred to a later roadmap phase.

_Verified: 2026-12-26T14:05:00Z_

_Verifier: the agent (gsd-verifier)_
