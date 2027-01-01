from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.rom import Rom, RomFile

# mypy: disable-error-code="attr-defined, name-defined, var-annotated"
from models.storage import (
    LegacyCatalogEntityKind,
    LegacyMigration,
    LegacyMigrationCatalogChange,
    LegacyMigrationState,
    PlatformStorageMapping,
)

from .legacy_migration_common import LegacyRollbackError, LegacyRollbackStatus


class LegacyRollbackGuardMixin:
    @staticmethod
    def _rollback_status(
        migration: LegacyMigration,
        mapping: PlatformStorageMapping,
        prior_mapping: PlatformStorageMapping | None = None,
        *,
        now: datetime | None = None,
    ) -> LegacyRollbackStatus:
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)
        expires_at = migration.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        expired = expires_at <= current
        mapping_matches = (
            migration.mapping_id == mapping.id
            and migration.platform_id == mapping.platform_id
            and migration.storage_root_id == mapping.storage_root_id
            and migration.relative_path == mapping.relative_path
        )
        prior_state_matches = not migration.prior_mapping_active or (
            prior_mapping is not None
            and prior_mapping.platform_id == migration.platform_id
            and prior_mapping.version == migration.prior_mapping_version
            and not prior_mapping.active
        )
        eligible = (
            migration.state == LegacyMigrationState.COMPLETED
            and migration.first_used_at is None
            and not expired
            and mapping_matches
            and mapping.active
            and mapping.version == 1
            and prior_state_matches
        )
        return LegacyRollbackStatus(
            migration_id=migration.id,
            migration_version=migration.version,
            platform_id=migration.platform_id,
            mapping_id=mapping.id,
            mapping_version=mapping.version,
            state=migration.state,
            rollback_eligible=eligible,
            first_used=migration.first_used_at is not None,
            first_use_operation=migration.first_use_operation,
            expires_at=expires_at,
            expired=expired,
        )

    @staticmethod
    def _load_rollback_mappings(
        session: Session, migration: LegacyMigration
    ) -> tuple[PlatformStorageMapping, PlatformStorageMapping | None]:
        if migration.mapping_id is None:
            raise LegacyRollbackError(
                "legacy_rollback_stale",
                migration_id=migration.id,
                platform_id=migration.platform_id,
                current_version=migration.version,
            )
        mapping_ids = {migration.mapping_id}
        if migration.prior_mapping_id is not None:
            mapping_ids.add(migration.prior_mapping_id)
        mappings = list(
            session.scalars(
                select(PlatformStorageMapping)
                .where(PlatformStorageMapping.id.in_(mapping_ids))
                .order_by(PlatformStorageMapping.id)
                .with_for_update(of=PlatformStorageMapping)
            ).all()
        )
        mapping = next(
            (item for item in mappings if item.id == migration.mapping_id), None
        )
        if mapping is None:
            raise LegacyRollbackError(
                "legacy_rollback_stale",
                migration_id=migration.id,
                platform_id=migration.platform_id,
                current_version=migration.version,
            )
        prior = next(
            (item for item in mappings if item.id == migration.prior_mapping_id),
            None,
        )
        return mapping, prior

    @staticmethod
    def _rollback_stale(migration: LegacyMigration) -> None:
        raise LegacyRollbackError(
            "legacy_rollback_stale",
            migration_id=migration.id,
            platform_id=migration.platform_id,
            current_version=migration.version,
        )

    @classmethod
    def _lock_rollback_catalog_changes(
        cls,
        session: Session,
        migration: LegacyMigration,
    ) -> tuple[
        list[LegacyMigrationCatalogChange],
        dict[int, Rom],
        dict[int, RomFile],
    ]:
        changes = list(
            session.scalars(
                select(LegacyMigrationCatalogChange)
                .where(LegacyMigrationCatalogChange.migration_id == migration.id)
                .order_by(
                    LegacyMigrationCatalogChange.entity_kind,
                    LegacyMigrationCatalogChange.entity_id,
                )
                .with_for_update(of=LegacyMigrationCatalogChange)
            ).all()
        )
        keys = [(change.entity_kind, change.entity_id) for change in changes]
        invalid_change = any(
            not change.lineage_valid
            or change.entity_id <= 0
            or not change.prior_missing_from_fs
            or change.entity_incarnation_token is None
            or (
                change.entity_kind == LegacyCatalogEntityKind.ROM.value
                and (
                    change.parent_rom_id is not None
                    or change.parent_incarnation_token is not None
                )
            )
            or (
                change.entity_kind == LegacyCatalogEntityKind.ROM_FILE.value
                and (
                    change.parent_rom_id is None
                    or change.parent_rom_id <= 0
                    or change.parent_incarnation_token is None
                )
            )
            or change.entity_kind
            not in {
                LegacyCatalogEntityKind.ROM.value,
                LegacyCatalogEntityKind.ROM_FILE.value,
            }
            for change in changes
        )
        if len(keys) != len(set(keys)) or invalid_change:
            cls._rollback_stale(migration)

        rom_change_ids = [
            change.entity_id
            for change in changes
            if change.entity_kind == LegacyCatalogEntityKind.ROM.value
        ]
        rom_changes = {
            change.entity_id: change
            for change in changes
            if change.entity_kind == LegacyCatalogEntityKind.ROM.value
        }
        file_ids = [
            change.entity_id
            for change in changes
            if change.entity_kind == LegacyCatalogEntityKind.ROM_FILE.value
        ]
        file_changes = {
            change.entity_id: change
            for change in changes
            if change.entity_kind == LegacyCatalogEntityKind.ROM_FILE.value
        }
        recorded_parent_ids = {
            change.parent_rom_id
            for change in file_changes.values()
            if change.parent_rom_id is not None
        }
        locked_rom_ids = sorted(set(rom_change_ids) | recorded_parent_ids)
        roms = (
            list(
                session.scalars(
                    select(Rom)
                    .where(Rom.id.in_(locked_rom_ids))
                    .order_by(Rom.id)
                    .with_for_update(of=Rom)
                ).all()
            )
            if locked_rom_ids
            else []
        )
        files = (
            list(
                session.scalars(
                    select(RomFile)
                    .where(RomFile.id.in_(file_ids))
                    .order_by(RomFile.id)
                    .with_for_update(of=RomFile)
                ).all()
            )
            if file_ids
            else []
        )
        roms_by_id = {rom.id: rom for rom in roms}
        files_by_id = {rom_file.id: rom_file for rom_file in files}
        if len(roms_by_id) != len(locked_rom_ids) or len(files_by_id) != len(file_ids):
            cls._rollback_stale(migration)
        if any(
            rom.platform_id != migration.platform_id
            or rom.missing_from_fs
            or rom.incarnation_token != rom_changes[rom_id].entity_incarnation_token
            for rom_id, rom in roms_by_id.items()
            if rom_id in rom_change_ids
        ) or any(
            rom_file.missing_from_fs
            or rom_file.rom_id != file_changes[rom_file.id].parent_rom_id
            or rom_file.incarnation_token
            != file_changes[rom_file.id].entity_incarnation_token
            or roms_by_id[rom_file.rom_id].platform_id != migration.platform_id
            or roms_by_id[rom_file.rom_id].incarnation_token
            != file_changes[rom_file.id].parent_incarnation_token
            for rom_file in files
        ):
            cls._rollback_stale(migration)
        return changes, roms_by_id, files_by_id
