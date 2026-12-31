---
phase: 94-za-reversible-correction-of-misclassified-collection-entries
verified: 2026-12-31T19:05:53Z
status: gaps_found
score: 3/7 must-haves verified
overrides_applied: 0
gaps:
  - truth: "The required public catalog visibility boundary covers the relevant entry points."
    status: failed
    reason: "List and ID reads, selected virtual-collection reads and manifest paths use the predicate; other collection, asset and aggregate paths remain uncovered and end-to-end visibility is unverified."
    artifacts:
      - path: backend/handler/database/catalog_visibility.py
        issue: "The public predicate is dormant and its coverage guard has no callers."
      - path: backend/handler/database/collections_handler.py
        issue: "Selected virtual membership and cover reads now use the predicate, but other independent collection paths remain unverified."
    missing:
      - "Integrate and verify the required reader boundaries, including privileged physical reads and cached resources, before relying on suppression."
  - truth: "ROM and scan publication participate in an evidenced transaction fence."
    status: failed
    reason: "The common blocking lock covers scan file and component reconciliation, but not all ROM creation, lifecycle, identity and scan publication paths; roms_core does not call the fence."
    artifacts:
      - path: backend/handler/database/roms_core.py
        issue: "The specified fence link is absent."
      - path: backend/handler/database/scan_write_fence.py
        issue: "The scan execution fence does not establish the required complete ROM owner fence."
    missing:
      - "Define and implement safe owner locking for the affected ROM, identity, lifecycle and scan publication paths, then demonstrate actual concurrent writers."
  - truth: "Affected user, collection and file relationships have transactional protection."
    status: failed
    reason: "Collection bulk mutations, user updates, existing file merges and deletions, ownership changes and track paths do not consistently acquire the ROM fence."
    artifacts:
      - path: backend/handler/database/collections_handler.py
        issue: "Membership mutations execute directly without the ROM fence."
      - path: backend/handler/database/roms_query_indexes.py
        issue: "Only selected insert paths lock; update and existing-file paths remain uncovered."
      - path: backend/handler/database/roms_files_sync.py
        issue: "File deletion is not fenced."
    missing:
      - "Coordinate old and new owner locks, bulk membership and relevant file/user paths, with contention and rollback evidence."
  - truth: "Affected media, assets and component relationships have transactional protection."
    status: failed
    reason: "Save and State merges, screenshot updates and deletions and several media and component writers remain unfenced or unverified."
    artifacts:
      - path: backend/handler/database/saves_handler.py
        issue: "Save merge does not acquire the fence."
      - path: backend/handler/database/states_handler.py
        issue: "State merge does not acquire the fence."
      - path: backend/handler/database/screenshots_handler.py
        issue: "Update and delete paths do not acquire the fence."
    missing:
      - "Protect the affected media and indirect owner paths and verify populated concurrent operations and their ordering."
---

# Phase 94 Verification Report

**Goal:** Establish bounded catalog visibility and transactional protection for ROMs and affected user, media and file relationships needed by a later reversible correction, without changing existing behavior or user data.

**Status:** gaps_found. Initial verification; no earlier verification report was present. The approved split excludes implementing correction, preview and undo in this phase. It does not exclude the requested foundation itself. Listing uncovered paths as future blockers is useful but does not establish their protection.

## Observable truths

| Truth | Status | Evidence |
| --- | --- | --- |
| Reader, writer and ownership boundaries are inventoried and their limits identified. | VERIFIED | `94-BOUNDARIES.md` enumerates principal models, readers, writers and explicitly unverified classes; it does not claim exhaustiveness. |
| A dormant visibility predicate preserves the present all-visible policy and physical source lookups. | VERIFIED | `catalog_visibility.py` returns SQL true; `roms_query_filters.py`, `roms_core.py` and `roms_query_results.py` use the respective predicates. This does not establish complete future visibility. |
| Required visibility covers independent public paths. | FAILED | Commit `fff6a9c47` adds the predicate to selected virtual-collection and manifest creation/access queries. Other collection, asset and aggregate paths remain uncovered or unverified; the guard is not called. |
| A transaction-owned parent locking primitive exists and records its limits. | VERIFIED | `catalog_rom_fence.py` implements ordered NOWAIT locks, a direct-owner recheck and a blocking single-owner writer lock. The available wave records report narrow isolated PostgreSQL and MariaDB probes, not a complete application proof. |
| ROM and scan publication are protected by the fence. | FAILED | Selected reconciliation calls use the lock, but the planned `roms_core` link and complete publication, source and lifecycle coverage are absent. |
| User, collection and file relationship changes are protected. | FAILED | Collection membership, user update, file delete and existing file merge bypass the helper; note and selected insert locks are only partial coverage. |
| Media, asset and component changes are protected and demonstrated. | FAILED | Save/State merge and screenshot update/delete bypass it; component-note proof uses a substituted missing-component resolver. |

**Score:** 3/7. The follow-up contract exists and specifies preview, confirmation, revision validation, recovery and undo, but it cannot convert missing foundations into verified protection.

## Artifacts and links

| Artifact or link | Status | Evidence |
| --- | --- | --- |
| `94-BOUNDARIES.md`, `94-FOLLOWUP-CONTRACT.md` | VERIFIED | Substantive inventories and handoff, including exclusions and no real-data correction. |
| `catalog_visibility.py` to list, ID, virtual collection and manifest queries | PARTIAL | Commit `fff6a9c47` adds calls for virtual membership/covers, manifest creation and selected manifest access. Independent asset, aggregate and other collection readers remain unproven. |
| `catalog_rom_fence.py` to scan reconciliation, selected notes, inserts and screenshots | PARTIAL | Calls exist in `roms_mutations.py`, `roms_query_indexes.py`, `roms_files_sync.py`, `roms_components_notes.py` and `screenshots_handler.py`. |
| `roms_core.py` to transaction fence | NOT WIRED | No fence import or call in this file. Existing database row locking elsewhere is not a complete shared protocol. |
| Coverage guards to a correction operation | NOT APPLICABLE TODAY | Both functions unconditionally raise but have no callers; a correction operation does not exist. They are not an enforcement boundary for a future implementation unless explicitly integrated. |

No dynamic UI artifact was introduced, so a rendering data-flow trace is not applicable.

## Evidence and checks

| Check | Result |
| --- | --- |
| `git diff --check` | Passed in this verifier process. |
| Source search for fence and predicate call sites | Confirmed partial wiring and missing links described above. |
| Additional collection and manifest evidence | The orchestrator reports an isolated SQLite virtual-collection probe and manifest SQL-construction check for `fff6a9c47`. These were not independently rerun or observed by this verifier; neither proves complete HTTP/download authorization, realistic database behavior or all collection readers. |
| Debt markers `TBD`, `FIXME`, `XXX` in changed backend modules | No matches. |
| Independent runtime spot-checks | Not run: the required behaviors need database services or mutations; no running service or real data was used. |
| Declared shell probes | No `probe-*.sh` declarations found. Temporary Python/database probes reported in wave records were not independently rerun; they are limited evidence, not verifier-observed results. |
| Full suites, browser, new tests | Not run under the job instructions. |

Wave reports 1-7 record isolated synthetic checks and their limitations. They do not demonstrate the unimplemented readers or writers. `23c309001` documents collection mutation lock ordering and confirms that collection writes remain unfenced. The added virtual-collection inner joins and manifest relationship checks also deserve verification against missing or orphaned related rows before assuming behavior is identical. MySQL, populated indirect mutations, complete application schemas, earlier writer snapshots, stable bulk owner sets and lock-order interactions remain unproven. Existing behavior preservation is not established end-to-end merely by the passing targeted probes; new blocking locks can change contention behavior.

## Requirements and documentation

The plans identify `Job 261231-021c, approved foundation split` rather than a formal requirement ID. Its inventory and follow-up contract portions are present. The explicitly requested protection for affected relationships is blocked by the missing paths above. `docs/BACKEND_ARCHITECTURE.md` and the phase inventory describe partial coverage and limits. The roadmap contains no separate success criteria for phase 94 and no specific later phase that can silently defer this approved foundation.

## Human verification

The phase adds no user-facing workflow. The human retains the final browser regression check of existing catalog behavior after technical gaps are closed; no claim of a completed live check is made. No correction or real user data change is authorized.

## Gaps summary

The primitive and contract are useful partial work, and correction is not implemented. However, coverage remains incomplete precisely in the user, file and media boundaries the first assignment was intended to protect. The uncalled guards and documentation are not substitutes for wiring and concurrent verification. Resolve the concrete gaps under the existing workflow before treating the foundation as complete.

_Verified: 2026-12-31T19:05:53Z; updated for commits 23c309001 and fff6a9c47_
_Verifier: gsd-verifier_
