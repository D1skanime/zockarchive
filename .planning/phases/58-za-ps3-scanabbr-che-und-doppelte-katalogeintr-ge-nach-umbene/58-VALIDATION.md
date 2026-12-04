---
phase: 58
slug: za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene
status: constrained-pre-uat
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-03
---

# Phase 58 - Validation Strategy

The human instruction overrides normal Nyquist test creation before live UAT:
no new or altered tests, guard tests, pixel tests, or complete suites may be run
in this phase. The post-acceptance follow-up must add targeted regression coverage.

## Existing verification only

| Area | Allowed pre-UAT evidence |
|---|---|
| Python correctness | targeted existing affected test files, if they already exist and remain applicable |
| Static quality | targeted typecheck/lint and backend build/import checks |
| Runtime | a controlled Dev mapping scan with stored/local data only, no external provider request |
| Human behavior | live UAT of the supplied Dev fixture after this job |

## Portable migration receipt

The additive source-identity revision requires two independent disposable
database receipts before Dev UAT. Create one token-labelled MariaDB resource
and a separately token-labelled PostgreSQL resource. For each resource alone,
run `alembic upgrade head`, `alembic downgrade -1`, and `alembic upgrade head`,
then record `alembic current` and inspect the identity-table foreign key plus
both unique constraints. The receipt must show the final revision and verify
one identity per ROM and one ROM per `(storage_root_id, device, inode)`. Remove
the exact token-scoped resource and anything it created after recording its
receipt. These resources must not share a DSN, container, database, network,
volume, or token, and neither may be a default, Dev, NAS, Team4s, existing, or
production resource.

## Pre-UAT SFO capability matrix

This matrix does not authorize a new test, a browser, a provider call, a full suite,
or Dev/NAS/production mutation. Existing named tests may be run only because they
already exist. The integration receipt uses a temporary local mapped fixture and the
regular scan command, not a mock capability.

| Case | Existing/static evidence | Controlled fixture/retest result |
|---|---|---|
| valid | `test_ps3_title_id.py`; `ReadCapability.binary_file().read(size)` | Valid bounded SFO reaches existing title-ID resolution. |
| absent | `_bounded_open_error(ENOENT)` returns raw `MissingStorageTargetError` for `for_mapping()` leaf reads | No SFO returns `None`, then ordinary filename/title fallback proceeds. |
| malformed | existing malformed parser test | No trusted SFO title ID and no abort. |
| oversized | `extract_title_id_from_sfo()` rejects payloads above 64 KiB | A 65,537-byte fixture proves the read cap and parser rejection without a further read. |
| conflicting | existing conflict parser test | Conflict warning/no exact release behavior remains. |
| denied | existing `test_read_context.py` mapping-denial case; direct storage error trace | Denial propagates; it is never converted to optional absence. |
| stale mapping | existing `test_read_context.py`; `execute_mapped_scan()` calls `MappingReadContext.boundary()` before `for_mapping()` | `StaleMappedReadError` occurs at the context boundary, before the helper can catch anything. |

Each receipt records temporary fixture location, mapping revision, provider-disabled
configuration, regular scan outcome, and redacted exception class. If a safe local
fixture cannot express a denied mode under the executing account, retain the existing
test plus exact code trace rather than weakening the error classification.

## Static downloader and Disc 1/Disc 2 preservation receipt

Before UAT, record the following source/fixture evidence without adding a test or
calling a provider/browser:

| Invariant | Evidence to record |
|---|---|
| Inclusive large-game gate | `meets_shared_download_threshold(total_size_bytes, member_count)` returns true at exactly `4_000_000_000` bytes. |
| File-count gate | The same predicate returns true at `21` members even when the aggregate is below 4 GB. |
| Inventory integrity | `shared_download_capability()` requires one non-missing FOLDER component with complete persisted members and SHA-256 evidence before it exposes capability. |
| Disc grouping | `group_dreamcast_disc_archives()` converts a complete consecutive same-base/same-extension Disc 1 + Disc 2 archive set into one canonical Disc-1 entry with both names in `grouped_source_files`. |
| Per-source download inventory | `FSRomsHandler.get_rom_files(..., grouped_source_files=...)` expands each grouped source, preserving individual `RomFile` evidence for existing manifest/download selection. |

Phase 58 modifies none of these downloader or disc-grouping modules. This receipt
records preservation of the existing contracts and does not claim that metadata or
catalog identity changes create a new multi-disc behavior.

## Static source-proof and hash-gate receipt

No new test is created for this receipt. Static inspection verifies that
`mapping_nested_proof_state` is initialized before recovery, that a mapped nested
entry starts `unproven`, and that only a unique persisted same-root descriptor
identity may set `descriptor_rebound`. The unproven guard blocks both the
CRC/MD5/SHA1 missing-ROM lookup and retained-identity hash reconnect paths. The
direct-mapping exact-relative-suffix path remains independent and records
`direct_suffix_rebound`; flat or non-mapped scans remain `not_applicable` without
descriptor persistence or changed hash behavior.

The fixture/UAT receipt must confirm that `FSRomsHandler.get_roms()` and the
collection-child route use the same authorized descriptor `STAT` seam, and that
the trusted `{storage_root_id, device, inode}` fact is persisted only after a
fully successful final-ROM scan. It must also retain the no-new-test downloader
receipt above: `meets_shared_download_threshold()` admits an inclusive
4,000,000,000-byte verified aggregate or more than 20 verified members;
`shared_download_capability()` requires one complete persisted folder manifest
with member hashes; `group_dreamcast_disc_archives()` makes a complete consecutive
same-base, same-extension Disc 1/Disc 2 set one canonical Disc-1 entry with
`grouped_source_files`; and `FSRomsHandler.get_rom_files()` expands every grouped
source into individual `RomFile` evidence. Phase 58 does not modify those
downloader or grouping files, so this is preservation evidence only, without a
browser, provider call, or new test.

## Deferred post-UAT regression coverage

- Real mapped `ReadCapability` cases for valid, missing, malformed, oversized,
  denied, and stale-mapping PARAM.SFO paths.
- Recorded source-identity recovery cases: a previously inventoried directory
  rename, an independent copied directory, missing identity, conflicts, and
  the historical 7068/7069 pair. Cover that an `unproven` mapped nested entry
  cannot enter either hash fallback, while direct-suffix and `not_applicable`
  paths retain their independent behavior. These targeted tests are deferred
  only until live UAT, not to a future feature phase.
- An idempotent second complete scan using an isolated fixture.

## Manual UAT evidence

- A complete platform-10 Dev scan completes without `worker_failed` for a directory
  with no `PS3_GAME/PARAM.SFO`.
- The known in-mapping 7068/7069 rename remains 7069 active and 7068 missing
  history with no auto-merge, deletion, state transfer, or inferred recovery.
- An ordinary nested directory discovered through `FSRomsHandler.get_roms()` records
  one root-scoped descriptor STAT fact only after a successful first scan. Rename
  that directory inside the same mapping and verify it retains its original row;
  an independently copied directory, with its own descriptor fact, remains a
  separate active physical variant.
- A missing, unreadable, unsafe, stale, or ambiguous directory identity produces no
  rebind or inferred persistence, and leaves the existing normal scan projection
  intact.
- The constrained scan record identifies the isolated fixture, active mapping
  revision, provider-disabled status, scan exclusivity, and affected active or
  historical row identities.
- A second unchanged scan stays idempotent.
- Disc 1 and Disc 2 remain individually downloadable.

## Sign-off

- [x] Test deferral is explicitly authorized until human live UAT.
- [ ] Post-UAT targeted regression tests requested by ki-run and added.
- [ ] Full-suite gate run by ki-run after acceptance.
