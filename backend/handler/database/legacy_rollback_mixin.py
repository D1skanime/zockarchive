from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session

# mypy: disable-error-code="attr-defined, name-defined, var-annotated"
from models.storage import (
    LegacyCatalogEntityKind,
    LegacyMigration,
    LegacyMigrationState,
    PlatformStorageMapping,
    StorageMappingAuditAction,
    StorageRoot,
)

from .legacy_migration_common import LegacyRollbackError, LegacyRollbackStatus


class LegacyRollbackMixin:
    @begin_session
    def get_rollback_status(
        self,
        migration_id: int,
        *,
        platform_id: int,
        now: datetime | None = None,
        session: Session = None,  # type: ignore
    ) -> LegacyRollbackStatus:
        migration = session.get(LegacyMigration, migration_id)
        if migration is None:
            raise LegacyRollbackError(
                "legacy_rollback_missing", migration_id=migration_id
            )
        if migration.platform_id != platform_id:
            raise LegacyRollbackError(
                "legacy_rollback_cross_platform",
                migration_id=migration_id,
                platform_id=platform_id,
            )
        mapping, prior_mapping = self._load_rollback_mappings(session, migration)
        return self._rollback_status(migration, mapping, prior_mapping, now=now)

    @begin_session
    def rollback_migration(
        self,
        migration_id: int,
        *,
        platform_id: int,
        expected_version: int,
        actor_user_id: int,
        actor_display_name: str,
        now: datetime | None = None,
        session: Session = None,  # type: ignore
    ) -> LegacyRollbackStatus:
        from handler.database.catalog_platform_fence import (
            lock_catalog_platforms,
            lock_catalog_storage_roots,
        )
        from handler.database.storage_handler import DBStorageHandler

        # Resolve without a lock, then acquire the common outer scope before
        # mapping and migration rows. Recheck the candidate after waiting.
        candidate = session.execute(
            select(
                LegacyMigration.platform_id,
                LegacyMigration.mapping_id,
                LegacyMigration.prior_mapping_id,
            ).where(LegacyMigration.id == migration_id)
        ).one_or_none()
        if candidate is not None and candidate.platform_id == platform_id:
            lock_catalog_platforms(session, (platform_id,))
            root_ids = session.scalars(
                select(StorageRoot.id)
                .where(StorageRoot.active.is_(True))
                .order_by(StorageRoot.id)
            ).all()
            lock_catalog_storage_roots(session, root_ids)
            mapping_ids = sorted(
                mapping_id
                for mapping_id in {candidate.mapping_id, candidate.prior_mapping_id}
                if mapping_id is not None
            )
            for mapping_id in mapping_ids:
                session.scalar(
                    select(PlatformStorageMapping.id)
                    .where(PlatformStorageMapping.id == mapping_id)
                    .with_for_update()
                )

        migration = session.scalar(
            select(LegacyMigration)
            .where(LegacyMigration.id == migration_id)
            .with_for_update(of=LegacyMigration)
            .execution_options(populate_existing=True)
        )
        if migration is not None and (
            candidate is None
            or (
                migration.platform_id,
                migration.mapping_id,
                migration.prior_mapping_id,
            )
            != tuple(candidate)
        ):
            raise LegacyRollbackError(
                "legacy_rollback_stale", migration_id=migration_id
            )
        if migration is None:
            raise LegacyRollbackError(
                "legacy_rollback_missing", migration_id=migration_id
            )
        if migration.platform_id != platform_id:
            raise LegacyRollbackError(
                "legacy_rollback_cross_platform",
                migration_id=migration_id,
                platform_id=platform_id,
            )
        if migration.version != expected_version:
            raise LegacyRollbackError(
                "legacy_rollback_stale",
                migration_id=migration_id,
                platform_id=platform_id,
                current_version=migration.version,
            )

        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)
        expires_at = migration.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= current:
            raise LegacyRollbackError(
                "legacy_rollback_expired",
                migration_id=migration_id,
                platform_id=platform_id,
                current_version=migration.version,
            )
        if migration.state != LegacyMigrationState.COMPLETED:
            raise LegacyRollbackError(
                "legacy_rollback_stale",
                migration_id=migration_id,
                platform_id=platform_id,
                current_version=migration.version,
            )
        if migration.first_used_at is not None:
            raise LegacyRollbackError(
                "legacy_rollback_ineligible",
                migration_id=migration_id,
                platform_id=platform_id,
                current_version=migration.version,
            )

        mapping, prior_mapping = self._load_rollback_mappings(session, migration)
        status = self._rollback_status(migration, mapping, prior_mapping, now=current)
        if not status.rollback_eligible:
            raise LegacyRollbackError(
                "legacy_rollback_stale",
                migration_id=migration_id,
                platform_id=platform_id,
                current_version=migration.version,
            )

        changes, roms_by_id, files_by_id = self._lock_rollback_catalog_changes(
            session, migration
        )

        old = DBStorageHandler._snapshot(mapping)
        mapping.active = False
        mapping.version += 1
        session.flush()
        if migration.prior_mapping_active:
            if (
                prior_mapping is None
                or prior_mapping.platform_id != migration.platform_id
                or prior_mapping.version != migration.prior_mapping_version
            ):
                raise LegacyRollbackError(
                    "legacy_rollback_stale",
                    migration_id=migration_id,
                    platform_id=platform_id,
                    current_version=migration.version,
                )
            prior_old = DBStorageHandler._snapshot(prior_mapping)
            prior_mapping.active = True
            prior_mapping.version += 1
            session.flush()
            DBStorageHandler._append_audit(
                session,
                prior_mapping,
                StorageMappingAuditAction.ACTIVATE,
                prior_old,
                DBStorageHandler._snapshot(prior_mapping),
                actor_user_id,
                actor_display_name,
            )
        self._after_migration_flush("rollback_mapping")

        for change in changes:
            row = (
                roms_by_id[change.entity_id]
                if change.entity_kind == LegacyCatalogEntityKind.ROM.value
                else files_by_id[change.entity_id]
            )
            row.missing_from_fs = change.prior_missing_from_fs
        session.flush()
        self._after_migration_flush("rollback_catalog")

        DBStorageHandler._append_audit(
            session,
            mapping,
            StorageMappingAuditAction.REMOVE,
            old,
            DBStorageHandler._snapshot(mapping),
            actor_user_id,
            actor_display_name,
        )
        self._after_migration_flush("rollback_audit")

        migration.state = LegacyMigrationState.ROLLED_BACK
        migration.version += 1
        migration.rolled_back_at = current
        session.flush()
        self._after_migration_flush("rollback_state")
        return self._rollback_status(migration, mapping, now=current)
