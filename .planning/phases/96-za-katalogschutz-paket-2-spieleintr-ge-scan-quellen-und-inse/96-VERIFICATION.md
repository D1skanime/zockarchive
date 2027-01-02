---
phase: 96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse
verified: 2027-01-02T06:05:51Z
status: human_needed
score: 6/6 must-haves technically evidenced
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 2/6
  gaps_closed:
    - "Real scan retry and current-state revalidation have targeted continuation evidence."
    - "An independent real RQ scan completed while another source transaction remained open."
    - "An admitted synthetic collection now exercises both source-lock races with physical identity."
    - "The reusable fixture includes rollback and a separately exercised natural retry, with a UAT handoff."
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "Run the isolated collection, collection-rollback and retry procedures in 96-UAT-HANDOFF.md and inspect ZA_UAT events."
    expected: "Both committed races show the matching source-lock wait and preserve corrected state without duplication; rollback permits completion with original state; retry completes with the synthetic description."
    why_human: "The project's live acceptance is reserved for the human and was not performed by this verifier."
---

# Phase 96: Catalog protection package 2 re-verification

**Goal:** Protect participating game entry, quick scan, retry, finalization, source identity and missing-row inserts using the catalog transaction contract, with isolated concurrency evidence and guards closed.

**Reviewed HEAD:** `b71ee3fda`. **Status:** human_needed. This is a technical assessment, not human acceptance, release or permission to open either guard. The original gaps were re-examined against continuation evidence and code; no override was applied.

## Observable truths

| Truth | Status | Evidence and boundaries |
| --- | --- | --- |
| Cooperating writers serialize logical and physical source identities, including absent rows. | VERIFIED | `catalog_source_fence.py:102` inserts and locks sorted identity rows for a clean READ COMMITTED transaction. `roms_core.py:127` locks and rechecks the logical key before insertion; `rom_source_identity_handler.py` and `catalog_source_mutation.py` use the same fence. Wave 1 records PostgreSQL commit, rollback, rebind, independent identity and integrity-conflict probes. |
| Coverage guards remain closed. | VERIFIED | `catalog_visibility.py:75` rejects suppression coverage and `catalog_rom_fence.py:58` rejects correction fence coverage. Other writer families and packages 3–6 remain outside this claim. |
| Quick scan, finalization and retry use current source evidence at participating write boundaries. | VERIFIED | `scan_write_fence.py` invokes folder and non-folder guard preparation, and `scan_catalog_evidence.py:140` locks source identities. Wave 2 records real RQ correction conflict, focused finalization and rollback checks, and the continuation records a naturally created checkpoint, interruption and restarted worker. The retry fixture uses a fake provider and is an individual-game scenario; not every possible provider or scan shape is proven. |
| A real independent scan can progress while a separate source is locked. | VERIFIED | Wave 2 continuation records the real file-scoped MariaDB/RQ scan B completing on the same platform and storage root while transaction A remained open. The earlier checked-write-only probe is not treated as equivalent. |
| The real collection scan demonstrates overwrite and absent-row races with deterministic ordering and physical identity. | VERIFIED | `za_catalog_source_uat_scenario.py` observes matching holder and waiter transactions and the same `catalog_source_locks` primary key, then performs the transaction mutation and checks resulting rows. Wave 3 continuation and handoff record both cases with an admitted M3U collection and physical identity. The initial flat-file historical overlap failures remain documented and are not represented as successful races. |
| Isolated fixture and handoff provide rollback, retry and reproducible acceptance steps. | VERIFIED | The fixture has `--collection`, `--collection-rollback` and `--retry`; `96-UAT-HANDOFF.md` records safe instructions and expected events. Wave 3 reports passing rollback and a natural two-worker retry separately. The retry is not a collection race, and the M3U fixture does not establish that every historical collection is scannable. |

**Score:** 6/6 technically evidenced; human acceptance remains outstanding.

## Artifacts and links

| Artifact or link | Result |
| --- | --- |
| Source fence, lock-table model and migration | Substantive transaction-owned lock implementation, used by insertion, source mutation and scan-evidence paths. |
| Checked scan writes → folder/non-folder guard → `lock_scan_source` → source fence | Wired in `scan_write_fence.py`, `scan_folder_write_guard.py`, `scan_nonfolder_guard.py` and `scan_catalog_evidence.py`. The plan's candidate metadata pipeline is not the actual common transaction boundary. |
| `za_catalog_source_uat.py` → scenario → real RQ worker | Wired; fixture instruments the lock entry, identifies InnoDB waiter/holder and compares resulting identity and state. Provider responses are substituted. |
| `96-01`, `96-02`, `96-03` summaries, Wave checks and handoff | Present. Review `96-REVIEW.md` records CR-01 corrected in `89b8f4df0` and CR-02 withdrawn after the natural new-insert restart probe. The actual `record_checked_game` implementation now records pending coordinator work; the targeted review declares no remaining findings. |

No dynamic UI artifacts are in scope, so a rendered-data trace is not applicable.

## Requirements coverage

| Requirement | Plans | Assessment |
| --- | --- | --- |
| CAT2-01 source fence and participating writers | 01, 02 | Satisfied within the package's participating-writer boundary; both wider coverage guards remain closed. |
| CAT2-02 scan races and independent sources | 02, 03 | Satisfied by scoped collection races and separate independent real RQ scan. |
| CAT2-03 isolated evidence and handoff | 03 | Satisfied technically; human execution and acceptance remain pending. |

The roadmap lists these IDs. No separate phase-specific mappings were found in `REQUIREMENTS.md`.

## Checks and limitations

This verifier inspected implementation, fixture, prior gaps, Wave reports, handoff and targeted review. No tests, probes, browser, full suite or external services were run during re-verification, as instructed. Therefore the reported execution outcomes are retained Wave evidence, not independent reruns. After this verification, the orchestrator ran the amended fixture at b71ee3fda: both collection commit races passed explicit physical assertions. The rollback run first exited 1 without retained error detail, then its one targeted rerun passed; Quick 270102-8ii records this unresolved first failure and adds safe diagnostic categories. The independent scan and natural retry continuation use job-local temporary harnesses rather than permanent tests. An earlier failed external DNS lookup is disclosed in Wave 2; subsequent runs blocked external DNS and substituted providers. No phase-specific conventional probe script was declared. A scan of the relevant new fence, evidence, guard and fixture files found no `TODO`, `TBD`, `FIXME` or `XXX` markers.

## Human verification required

Follow `96-UAT-HANDOFF.md` on isolated resources. Check the ordered `ZA_UAT` events and before/after IDs, logical and physical identities, row counts and values for both commit races and rollback. Run the separately documented retry and confirm the expected checkpoint and completion events. The human must evaluate these results; neither this report nor a Wave result grants acceptance, guard activation, merge or release.

_Verifier: gsd-verifier; no commit created._

## Independent review follow-up

The conversion database writer now joins the canonical source fence before its
ROM lock and rejects stale source snapshots and occupied destinations. This
follow-up is supported by static checks and an isolated PostgreSQL probe of the
actual database writer. It observed a lock wait and stale-state rejection, an
occupied destination conflict, rollback and a successful retry. No browser run
was performed.
The earlier race evidence did not exercise conversion. Its filesystem move
occurs before the database transaction, leaving an observable scan window;
compensation is best effort. The guards remain closed and full protection is
not claimed.
