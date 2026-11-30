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
