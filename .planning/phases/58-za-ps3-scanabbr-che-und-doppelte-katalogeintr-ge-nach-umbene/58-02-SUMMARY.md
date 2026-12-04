---
phase: 58-za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene
plan: 02
subsystem: database
tags: [sqlalchemy, alembic, mariadb, postgresql, scan-identity]
requires:
  - phase: 57
    provides: Mapped PS3 scan infrastructure and descriptor inventory evidence
provides:
  - Root-scoped opaque directory source identity storage without historical backfill
  - Locked, proof-only source identity lookup outcomes for later scan reconciliation
affects: [mapped scans, catalog reconciliation, rename recovery]
tech-stack:
  added: []
  patterns:
    - Persist descriptor facts only after a completed scan, never from path or metadata evidence.
    - Resolve rename proof with a root-scoped locked lookup and explicit conservative states.
key-files:
  created:
    - backend/models/rom/_source_identity.py
    - backend/alembic/versions/0154_rom_source_directory_identity.py
    - backend/handler/database/rom_source_identity_handler.py
  modified:
    - backend/models/rom/_aggregate.py
    - backend/models/rom/__init__.py
key-decisions:
  - "Directory source identity is an opaque storage-root/device/inode fact, not a content or metadata fingerprint."
  - "Missing historical source identity returns a non-rebinding state and is never inferred."
patterns-established:
  - "A source identity collision is non-destructive: it returns an explicit outcome instead of selecting another ROM."
requirements-completed: [SCAN-01, SCAN-02, SCAN-06, SAFE-06, CAT-02]
duration: 10min
completed: 2026-12-04
---

# Phase 58 Plan 02: Portable Source Directory Identity Summary

**Root-scoped descriptor identity storage, a locked no-inference repository seam, and reversible MariaDB/PostgreSQL migration receipts enable proof-backed future directory renames.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-04T00:32:00Z
- **Completed:** 2026-12-04T00:40:18Z
- **Tasks:** 3/3 completed
- **Files modified:** 5

## Accomplishments

- Added `rom_source_directory_identities` with one identity per ROM and one ROM per trusted `(storage_root_id, device, inode)` fact.
- Kept the schema additive and deliberately omitted every historical backfill path, including path, content, metadata, provider, size, hash, and Dev-row inference.
- Added locked persistence and lookup decisions for `rebindable_missing`, `active_variant`, `historical_unproven`, and `ambiguous_or_absent` outcomes.
- Verified the revision independently on disposable MariaDB and PostgreSQL resources, including forward, one-step reverse, and forward migration sequences.

## Task Commits

1. **Task 1: Add a portable source-directory identity model and migration** - `d25299a73` (feat)
2. **Task 2: Create the locked source identity repository seam** - `67b6f83d2` (feat)
3. **Task 3: Prove the migration reverses independently on MariaDB and PostgreSQL** - verification only, no source commit

## Files Created/Modified

- `backend/models/rom/_source_identity.py` - Defines the opaque identity row and portable unique constraints.
- `backend/models/rom/_aggregate.py` - Exposes the one-to-one identity relationship from the ROM aggregate.
- `backend/models/rom/__init__.py` - Registers the focused ORM model with the existing compatibility package.
- `backend/alembic/versions/0154_rom_source_directory_identity.py` - Creates and drops the additive portable table with no data update.
- `backend/handler/database/rom_source_identity_handler.py` - Owns locked exact lookup and non-destructive identity persistence.

## Decisions Made

- Used signed portable `BigInteger` columns for descriptor device and inode values, avoiding unsigned or dialect-specific types.
- Applied only the ROM foreign key. `storage_root_id` remains a trusted scope fact, so the repository never derives identity from root paths or caller-provided prefixes.
- Treated an unavailable fact as `ambiguous_or_absent` without issuing an ownership guess; an exact fact with no historical record is `historical_unproven`.

## Migration Verification

Both receipts used separately created containers, networks, databases, configuration roots, tokens, and verifier processes. No repository-default, Dev, NAS, Team4s, or production database was contacted.

| Dialect | Token | Sequence | Final revision | Inspected constraints | Cleanup |
| --- | --- | --- | --- | --- | --- |
| MariaDB | `51b9d72d3f2b37a4f2f99e85` | `upgrade head` -> `downgrade -1` -> `upgrade head` -> `current` | `0154_rom_source_directory_identity (head)` | `fk_rom_source_directory_identities_rom_id`; `uq_rom_source_directory_identities_rom_id`; `uq_rom_source_directory_identities_root_device_inode` | Passed |
| PostgreSQL | `88abecd84df7344cf8632e8e` | `upgrade head` -> `downgrade -1` -> `upgrade head` -> `current` | `0154_rom_source_directory_identity (head)` | `fk_rom_source_directory_identities_rom_id`; `uq_rom_source_directory_identities_rom_id`; `uq_rom_source_directory_identities_root_device_inode` | Passed |

The foreign key binds an identity to its ROM. The two unique constraints enforce one identity per ROM and one ROM per root-scoped descriptor fact.

## Verification

- PASS: `uv run alembic heads` reported `0154_rom_source_directory_identity (head)` using a disposable local configuration root.
- PASS: `python -m compileall` for the source identity model and repository seam, with a disposable pycache root.
- PASS: Scoped `trunk check` for all five changed source and migration files.
- PASS: `git diff --check`.
- PASS: MariaDB and PostgreSQL independent reversible-migration receipts above, followed by exact token-scoped resource absence checks.

## Deviations from Plan

None - plan implementation executed as specified.

## Issues Encountered

- The first two disposable MariaDB attempts reached container-local readiness before a host verifier could complete a TCP handshake. Both resources were removed immediately and never used as receipts. The successful MariaDB receipt used a new token, dedicated network, a loop that verified the actual host driver connection, and strict failure handling before Alembic ran.

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 58-03 can carry authorized descriptor `STAT` facts through mapped nested scans and persist them only after complete scan success.
- Existing historical rows, including 7068 and 7069, remain unproven and are not eligible for source-identity reassociation.

## Self-Check: PASSED

- Confirmed all five changed source/migration files and this summary exist.
- Confirmed task commits `d25299a73` and `67b6f83d2` exist in Git history.

---
*Phase: 58-za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene*
*Completed: 2026-12-04*
