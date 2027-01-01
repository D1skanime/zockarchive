from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import select

# mypy: disable-error-code="attr-defined, name-defined, var-annotated"
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from decorators.database import begin_session
from exceptions.storage_exceptions import StorageResolutionError
from models.storage import (
    LegacyCatalogEntityKind,
    LegacyDetectionResult,
    LegacyMigration,
    LegacyMigrationCatalogChange,
    LegacyMigrationState,
    StorageMappingAuditAction,
)

from .legacy_migration_common import (
    LegacyDetectionResultError,
    LegacyMigrationOutcome,
    _LegacyCatalogSelection,
)

if TYPE_CHECKING:
    from handler.storage.legacy_migration import (
        LegacyImpactConfirmation,
    )


class LegacyMigrateMixin:
    @begin_session
    def migrate_platform(
        self,
        confirmation: LegacyImpactConfirmation,
        *,
        actor_user_id: int,
        actor_display_name: str,
        now: datetime | None = None,
        session: Session = None,  # type: ignore
    ) -> LegacyMigrationOutcome:
        from exceptions.storage_exceptions import (
            DuplicateStorageMappingError,
            StoragePersistenceError,
        )
        from handler.database.roms_handler import DBRomsHandler
        from handler.database.storage_handler import DBStorageHandler
        from handler.filesystem.storage_composition import (
            OWNED_STORAGE_PATHS,
            StorageCompositionConfig,
            build_storage_composition,
        )
        from handler.storage.legacy_migration import (
            LEGACY_OBSERVATION_DEADLINE_SECONDS,
            detect_legacy_storage,
        )

        selections: list[_LegacyCatalogSelection] = []
        impact = self._preview_impact(
            session,
            confirmation.detection_result_id,
            platform_id=confirmation.platform_id,
            expected_result_version=confirmation.result_version,
            now=now,
            selection_out=selections,
        )
        if (
            impact.state != "ready"
            or impact.confirmation != confirmation
            or len(selections) != 1
        ):
            raise LegacyDetectionResultError(
                "legacy_impact_stale",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=confirmation.result_version,
            )

        platform, root, _ = self._lock_context(
            session, confirmation.platform_id, confirmation.storage_root_id
        )
        selection = selections[0]
        locked_roms = selection.roms
        locked_files = selection.rom_files
        current_catalog_fingerprint = self._catalog_fingerprint(
            session, confirmation.platform_id
        )
        try:
            composition = build_storage_composition(
                StorageCompositionConfig(
                    Path(root.container_path),
                    OWNED_STORAGE_PATHS,
                    legacy_external_root_id=root.id,
                )
            )
            fresh = detect_legacy_storage(
                composition.legacy_external,
                platform_id=platform.id,
                storage_root_id=root.id,
                fs_slug=platform.fs_slug,
                time_budget=LEGACY_OBSERVATION_DEADLINE_SECONDS,
            )
        except (StorageResolutionError, OSError, ValueError, TypeError):
            raise LegacyDetectionResultError(
                "legacy_impact_stale",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=confirmation.result_version,
            ) from None
        fresh_identity_digests = tuple(
            digest.hex() for digest in fresh.source_identity_digests
        )
        if (
            not fresh.selectable
            or fresh.proposed_relative_path != confirmation.relative_path
            or fresh.source_fingerprint != confirmation.source_fingerprint
            or fresh.observed_identity_count != len(fresh_identity_digests)
            or fresh_identity_digests != selection.persisted_identity_digests
            or current_catalog_fingerprint != confirmation.catalog_fingerprint
        ):
            raise LegacyDetectionResultError(
                "legacy_impact_stale",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=confirmation.result_version,
            )
        locked_roms_by_id = {rom.id: rom for rom in locked_roms}
        catalog_changes = [
            LegacyMigrationCatalogChange(
                entity_kind=LegacyCatalogEntityKind.ROM.value,
                entity_id=rom.id,
                prior_missing_from_fs=rom.missing_from_fs,
                entity_incarnation_token=rom.incarnation_token,
                lineage_valid=True,
            )
            for rom in locked_roms
            if rom.id in selection.rom_ids and rom.missing_from_fs
        ] + [
            LegacyMigrationCatalogChange(
                entity_kind=LegacyCatalogEntityKind.ROM_FILE.value,
                entity_id=rom_file.id,
                prior_missing_from_fs=rom_file.missing_from_fs,
                entity_incarnation_token=rom_file.incarnation_token,
                parent_rom_id=rom_file.rom_id,
                parent_incarnation_token=(
                    locked_roms_by_id[rom_file.rom_id].incarnation_token
                ),
                lineage_valid=True,
            )
            for rom_file in locked_files
            if rom_file.id in selection.rom_file_ids and rom_file.missing_from_fs
        ]

        existing = session.scalar(
            select(LegacyMigration)
            .where(
                LegacyMigration.detection_result_id == confirmation.detection_result_id
            )
            .with_for_update(of=LegacyMigration)
        )
        if existing is not None:
            raise LegacyDetectionResultError(
                "legacy_migration_conflict",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=confirmation.result_version,
            )

        try:
            mapping = DBStorageHandler._create_mapping_record(
                session,
                confirmation.platform_id,
                confirmation.storage_root_id,
                confirmation.relative_path,
            )
        except (DuplicateStorageMappingError, StoragePersistenceError):
            raise LegacyDetectionResultError(
                "legacy_impact_stale",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=confirmation.result_version,
            ) from None
        self._after_migration_flush("mapping")

        reconnected, unmatched = DBRomsHandler().reconnect_legacy_catalog(
            confirmation.platform_id,
            rom_ids=selection.rom_ids,
            rom_file_ids=selection.rom_file_ids,
            session=session,
        )
        if (
            reconnected != confirmation.reconnectable_catalog_count
            or unmatched != confirmation.unmatched_catalog_count
        ):
            raise LegacyDetectionResultError(
                "legacy_impact_stale",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=confirmation.result_version,
            )
        session.flush()
        self._after_migration_flush("catalog")

        DBStorageHandler._append_audit(
            session,
            mapping,
            StorageMappingAuditAction.CREATE,
            None,
            DBStorageHandler._snapshot(mapping),
            actor_user_id,
            actor_display_name,
        )
        self._after_migration_flush("audit")

        completed_at = now or datetime.now(timezone.utc)
        if completed_at.tzinfo is None:
            completed_at = completed_at.replace(tzinfo=timezone.utc)
        migration = LegacyMigration(
            detection_result_id=confirmation.detection_result_id,
            platform_id=confirmation.platform_id,
            storage_root_id=confirmation.storage_root_id,
            mapping_id=mapping.id,
            relative_path=confirmation.relative_path,
            state=LegacyMigrationState.COMPLETED,
            version=1,
            actor_user_id=actor_user_id,
            prior_mapping_id=confirmation.observed_mapping_id,
            prior_mapping_version=confirmation.observed_mapping_version,
            prior_mapping_active=(confirmation.observed_mapping_id is not None),
            reconnected_catalog_count=reconnected,
            unmatched_catalog_count=unmatched,
            expires_at=confirmation.expires_at,
            completed_at=completed_at,
            catalog_changes=catalog_changes,
        )
        result = session.get(LegacyDetectionResult, confirmation.detection_result_id)
        if result is None or result.version != confirmation.result_version:
            raise LegacyDetectionResultError(
                "legacy_detection_stale",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=(result.version if result is not None else None),
            )
        result.version += 1
        session.add(migration)
        try:
            session.flush()
        except IntegrityError:
            raise LegacyDetectionResultError(
                "legacy_migration_conflict",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=confirmation.result_version,
            ) from None
        self._after_migration_flush("rollback")

        return LegacyMigrationOutcome(
            state=LegacyMigrationState.COMPLETED.value,
            migration_id=migration.id,
            migration_version=migration.version,
            mapping_id=mapping.id,
            mapping_version=mapping.version,
            platform_id=mapping.platform_id,
            storage_root_id=mapping.storage_root_id,
            reconnected_catalog_count=reconnected,
            unmatched_catalog_count=unmatched,
        )
