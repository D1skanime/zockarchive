# Phase 54 Context

## Authorized scope

UAT rejection 261129-008b expands the behavior-preserving refactor to the 20
handwritten production files confirmed below. No migration, NAS access,
deployment, Team4S change, behavior change, or legacy-v1 refactor is allowed.

## Verified baseline inventory

| Lines | Path |
| ---: | --- |
| 4816 | backend/handler/database/roms_handler.py |
| 4596 | backend/adapters/services/igdb.py |
| 2271 | backend/handler/metadata/tgdb_handler.py |
| 2220 | backend/endpoints/roms/__init__.py |
| 1722 | backend/handler/scan_handler.py |
| 1532 | backend/handler/metadata/hasheous_handler.py |
| 1523 | backend/handler/metadata/igdb_handler.py |
| 1515 | backend/models/rom.py |
| 1487 | backend/handler/database/legacy_migration_handler.py |
| 1394 | backend/handler/metadata/moby_handler.py |
| 1348 | backend/endpoints/storage.py |
| 1333 | frontend/src/v2/components/Gallery/GalleryShell.vue |
| 1310 | backend/handler/metadata/ss_handler.py |
| 1142 | backend/endpoints/responses/rom.py |
| 1096 | backend/endpoints/feeds.py |
| 1092 | frontend/src/v2/views/Player/EmulatorJS.vue |
| 1086 | backend/config/config_manager.py |
| 1042 | frontend/src/v2/lib/forms/ZATextField/ZATextField.vue |
| 1040 | frontend/src/services/api/rom.ts |
| 1037 | frontend/src/v2/components/GameCard/GameCard.vue |

## Preserved contracts

Public imports, route decorators, SQLAlchemy/Pydantic identity, singleton
handlers, patch seams, transactions, locks and async lifecycles remain stable.
Model and response candidates require explicit exception analysis.

## Scope history

- 30.11.2026 (Mensch, morning): scope narrowed to the four extractions
  completed up to that point (ROM model package facade, ROM loading
  policy, TGDB and Hasheous platform data).
- 30.11.2026 (Mensch, same day, later): narrowing reversed. Claude
  continues the same job in place of Codex, with the full 20-file scope
  back in effect, working through the existing Plans 54-01..54-06 in
  order. `backend/models/rom.py` is now the `backend/models/rom/` package
  (file renamed to a package during the 29.11 pass, further split into
  focused submodules during this continuation).

## Current baseline (re-verified 30.11.2026, Claude continuation)

| Lines | Path | Status |
| ---: | --- | --- |
| 3231 | backend/handler/database/roms_handler.py | Partially decomposed (Plan 54-01, Task 1: 2/3 extractions done) |
| 4596 | backend/adapters/services/igdb.py | Unchanged (Plan 54-02 pending) |
| 2220 | backend/endpoints/roms/__init__.py | Unchanged (Plan 54-05 pending) |
| 1722 | backend/handler/scan_handler.py | Unchanged (Plan 54-01, Task 2 pending) |
| 1523 | backend/handler/metadata/igdb_handler.py | Unchanged (Plan 54-04 pending) |
| 1487 | backend/handler/database/legacy_migration_handler.py | Unchanged (Plan 54-06 pending) |
| 1394 | backend/handler/metadata/moby_handler.py | Unchanged (Plan 54-04 pending) |
| 1348 | backend/endpoints/storage.py | Unchanged (Plan 54-06 pending) |
| 1333 | frontend/src/v2/components/Gallery/GalleryShell.vue | Unchanged, out of this continuation's scope |
| 1310 | backend/handler/metadata/ss_handler.py | Unchanged (Plan 54-04 pending) |
| 1142 | backend/endpoints/responses/rom.py | Unchanged (Plan 54-05 pending) |
| 1096 | backend/endpoints/feeds.py | Unchanged (Plan 54-06 pending) |
| 1092 | frontend/src/v2/views/Player/EmulatorJS.vue | Unchanged, out of this continuation's scope |
| 1086 | backend/config/config_manager.py | Unchanged (Plan 54-04 pending) |
| 1042 | frontend/src/v2/lib/forms/ZATextField/ZATextField.vue | Unchanged, out of this continuation's scope |
| 1040 | frontend/src/services/api/rom.ts | Unchanged, out of this continuation's scope |
| 1037 | frontend/src/v2/components/GameCard/GameCard.vue | Unchanged, out of this continuation's scope |

`backend/models/rom/` (formerly `backend/models/rom.py`, 1515 lines) is now
genuinely split into 7 focused submodules (largest: `_aggregate.py` at 616
lines, the `Rom` class itself plus its incarnation-token wiring, documented
as a decomposition exception since it is one coherent SQLAlchemy mapped
class). `backend/utils/archives.py` (728 lines originally) was already
split in Phase 53 and received two review-fix corrections this pass
(live `SEVEN_ZIP_PATH`/`BSDTAR_PATH` lookups via module `__getattr__`
instead of frozen copies, and the original `AttributeError`-on-`None`
exception shape restored in `read_tar_file`).
