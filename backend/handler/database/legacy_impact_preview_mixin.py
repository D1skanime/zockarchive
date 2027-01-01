from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from exceptions.storage_exceptions import StorageResolutionError

# mypy: disable-error-code="attr-defined, name-defined, var-annotated"
from models.storage import LegacyDetectionResult

from .legacy_migration_common import LegacyDetectionResultError, _LegacyCatalogSelection

if TYPE_CHECKING:
    from handler.storage.legacy_migration import (
        LegacyImpactConfirmation,
        LegacyMigrationImpact,
    )


class LegacyImpactPreviewMixin:
    def _preview_impact(
        self,
        session: Session,
        result_id: int,
        *,
        platform_id: int,
        expected_result_version: int,
        now: datetime | None,
        selection_out: list[_LegacyCatalogSelection] | None = None,
    ) -> LegacyMigrationImpact:
        from handler.filesystem.storage_resolver import normalize_relative_path
        from handler.storage.legacy_migration import (
            LegacyImpactConfirmation,
            LegacyImpactPlannedEffects,
            LegacyImpactProposedMapping,
            LegacyMigrationImpact,
        )

        identity = session.execute(
            select(
                LegacyDetectionResult.platform_id, LegacyDetectionResult.storage_root_id
            ).where(LegacyDetectionResult.id == result_id)
        ).one_or_none()
        if identity is None:
            raise LegacyDetectionResultError(
                "legacy_detection_missing", result_id=result_id
            )
        if identity.platform_id != platform_id:
            raise LegacyDetectionResultError(
                "legacy_detection_cross_platform",
                result_id=result_id,
                platform_id=platform_id,
            )
        platform, root, mappings = self._lock_context(
            session, identity.platform_id, identity.storage_root_id
        )
        result = session.scalar(
            select(LegacyDetectionResult)
            .where(LegacyDetectionResult.id == result_id)
            .with_for_update(of=LegacyDetectionResult)
        )
        if result is None:
            raise LegacyDetectionResultError(
                "legacy_detection_missing", result_id=result_id
            )
        if result.version != expected_result_version:
            raise LegacyDetectionResultError(
                "legacy_detection_stale",
                result_id=result_id,
                platform_id=platform_id,
                current_version=result.version,
            )
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)
        expiry = result.expires_at
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        if expiry <= current:
            raise LegacyDetectionResultError(
                "legacy_detection_expired",
                result_id=result_id,
                platform_id=platform_id,
                current_version=result.version,
            )
        if any(mapping.platform_id == platform_id for mapping in mappings):
            return self._manual_impact(result, "active_mapping_conflict")
        if not root.active:
            return self._manual_impact(result, "inactive_storage_root")
        if not result.selectable or result.proposed_relative_path is None:
            return self._manual_impact(result, result.safe_problem_code)
        try:
            relative_path = normalize_relative_path(result.proposed_relative_path)
        except StorageResolutionError:
            return self._manual_impact(result, "unsafe_platform_identity")
        if any(
            mapping.storage_root_id == result.storage_root_id
            and self._paths_overlap(relative_path, mapping.relative_path)
            for mapping in mappings
        ):
            return self._manual_impact(result, "mapping_overlap")
        locked_roms, locked_files = self._lock_catalog(session, platform_id)
        persisted_identity_digests = self._lock_source_identity_digests(
            session, result.id
        )
        if (
            not persisted_identity_digests
            or len(persisted_identity_digests) != result.observed_files
        ):
            raise LegacyDetectionResultError(
                "legacy_detection_stale",
                result_id=result.id,
                platform_id=platform_id,
                current_version=result.version,
            )
        selection = self._select_catalog(
            platform.fs_slug, locked_roms, locked_files, persisted_identity_digests
        )
        if selection_out is not None:
            selection_out.append(selection)
        reconnectable = len(selection.rom_ids)
        unmatched = selection.unmatched_rom_count
        problems = selection.problems
        if result.safe_problem_code is not None:
            problems = (self._impact_problem(result.safe_problem_code),) + problems
        proposed = LegacyImpactProposedMapping(
            platform_id, result.storage_root_id, relative_path
        )
        confirmation = LegacyImpactConfirmation(
            result.id,
            result.version,
            platform_id,
            result.storage_root_id,
            relative_path,
            result.observed_mapping_id,
            result.observed_mapping_version,
            reconnectable,
            unmatched,
            result.source_fingerprint,
            self._catalog_fingerprint(session, platform_id),
            expiry,
        )
        return LegacyMigrationImpact(
            "ready",
            proposed,
            reconnectable,
            unmatched,
            problems[:10],
            LegacyImpactPlannedEffects(1, reconnectable, unmatched, 1, 1),
            confirmation,
        )

    @begin_session
    def preview_migration_impact(
        self,
        result_id: int,
        *,
        platform_id: int,
        expected_result_version: int,
        now: datetime | None = None,
        session: Session = None,  # type: ignore
    ) -> LegacyMigrationImpact:
        return self._preview_impact(
            session,
            result_id,
            platform_id=platform_id,
            expected_result_version=expected_result_version,
            now=now,
        )

    @begin_session
    def validate_impact_confirmation(
        self,
        confirmation: LegacyImpactConfirmation,
        *,
        now: datetime | None = None,
        session: Session = None,  # type: ignore
    ) -> LegacyMigrationImpact:
        impact = self._preview_impact(
            session,
            confirmation.detection_result_id,
            platform_id=confirmation.platform_id,
            expected_result_version=confirmation.result_version,
            now=now,
        )
        if impact.confirmation != confirmation:
            raise LegacyDetectionResultError(
                "legacy_impact_stale",
                result_id=confirmation.detection_result_id,
                platform_id=confirmation.platform_id,
                current_version=confirmation.result_version,
            )
        return impact
