from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from decorators.database import begin_session, scan_shared_writer

# mypy: disable-error-code="attr-defined, name-defined, var-annotated"
from models.storage import (
    LegacyDetectionResult,
    LegacyMigration,
    LegacyMigrationState,
    PlatformStorageMapping,
)

from .legacy_migration_common import LegacyDetectionResultError


class LegacyDetectionResultMixin:
    @begin_session
    @scan_shared_writer
    def mark_first_use(
        self,
        mapping_id: int,
        *,
        expected_revision: int,
        operation: str,
        now: datetime | None = None,
        session: Session = None,  # type: ignore
    ) -> LegacyMigration | None:
        if operation not in {"scan", "hash", "stream", "play", "download"}:
            raise ValueError("unsupported legacy first-use operation")

        # MappingReadContext may already hold this row. Keep mapping before
        # migration, matching rollback and avoiding an inverse lock cycle.
        mapping = session.scalar(
            select(PlatformStorageMapping)
            .where(PlatformStorageMapping.id == mapping_id)
            .options(
                selectinload(PlatformStorageMapping.platform),
                selectinload(PlatformStorageMapping.storage_root),
            )
            .with_for_update(of=PlatformStorageMapping)
        )
        migration = session.scalar(
            select(LegacyMigration)
            .where(LegacyMigration.mapping_id == mapping_id)
            .with_for_update(of=LegacyMigration)
        )
        if migration is None:
            return None
        if (
            migration.state != LegacyMigrationState.COMPLETED
            or mapping is None
            or mapping.id != migration.mapping_id
            or not mapping.active
            or mapping.version != expected_revision
        ):
            from exceptions.storage_read import StaleMappedReadError

            raise StaleMappedReadError(mapping_id, expected_revision)

        if migration.first_used_at is None:
            first_used_at = now or datetime.now(timezone.utc)
            if first_used_at.tzinfo is None:
                first_used_at = first_used_at.replace(tzinfo=timezone.utc)
            migration.first_used_at = first_used_at
            migration.first_use_operation = operation
            migration.version += 1
            session.flush()
        return migration

    @begin_session
    def get_detection_result(
        self,
        result_id: int,
        *,
        session: Session = None,  # type: ignore
    ) -> LegacyDetectionResult:
        result = session.get(LegacyDetectionResult, result_id)
        if result is None:
            raise LegacyDetectionResultError(
                "legacy_detection_missing", result_id=result_id
            )
        return result

    @begin_session
    def require_detection_result(
        self,
        result_id: int,
        *,
        platform_id: int,
        expected_version: int,
        consume: bool = False,
        now: datetime | None = None,
        session: Session = None,  # type: ignore
    ) -> LegacyDetectionResult:
        result = session.scalar(
            select(LegacyDetectionResult)
            .where(LegacyDetectionResult.id == result_id)
            .with_for_update(of=LegacyDetectionResult)
        )
        if result is None:
            raise LegacyDetectionResultError(
                "legacy_detection_missing", result_id=result_id
            )
        if result.platform_id != platform_id:
            raise LegacyDetectionResultError(
                "legacy_detection_cross_platform",
                result_id=result_id,
                platform_id=platform_id,
            )
        if result.version != expected_version:
            raise LegacyDetectionResultError(
                "legacy_detection_stale",
                result_id=result_id,
                platform_id=platform_id,
                current_version=result.version,
            )
        current_time = now or datetime.now(timezone.utc)
        if current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=timezone.utc)
        expires_at = result.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= current_time:
            raise LegacyDetectionResultError(
                "legacy_detection_expired",
                result_id=result_id,
                platform_id=platform_id,
                current_version=result.version,
            )
        if result.completed_at is None or not result.selectable:
            raise LegacyDetectionResultError(
                "legacy_detection_unselectable",
                result_id=result_id,
                platform_id=platform_id,
                current_version=result.version,
            )
        if consume:
            result.version += 1
            session.flush()
        return result
