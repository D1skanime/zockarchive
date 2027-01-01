from __future__ import annotations

import hashlib
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from exceptions.storage_exceptions import (
    MissingStoragePlatformError,
    MissingStorageRootError,
)
from models.platform import Platform

# mypy: disable-error-code="attr-defined, name-defined, var-annotated"
from models.storage import (
    LegacyDetectionResult,
    LegacyDetectionSourceIdentity,
    LegacyDetectionState,
    PlatformStorageMapping,
    StorageRoot,
)

from .legacy_migration_common import (
    LEGACY_DETECTION_TTL_HOURS,
    LegacyDetectionContext,
    LegacyDetectionResultError,
)

if TYPE_CHECKING:
    from handler.storage.legacy_migration import (
        LegacyDetectionOutcome,
    )


class LegacyDetectionMixin:
    @staticmethod
    def _lock_context(
        session: Session, platform_id: int, storage_root_id: int
    ) -> tuple[Platform, StorageRoot, list[PlatformStorageMapping]]:
        platform = session.scalar(
            select(Platform)
            .where(Platform.id == platform_id)
            .with_for_update(of=Platform)
        )
        if platform is None:
            raise MissingStoragePlatformError(platform_id)
        roots = session.scalars(
            select(StorageRoot).order_by(StorageRoot.id).with_for_update()
        ).all()
        root = next((item for item in roots if item.id == storage_root_id), None)
        if root is None:
            raise MissingStorageRootError(storage_root_id)
        mappings = list(
            session.scalars(
                select(PlatformStorageMapping)
                .where(PlatformStorageMapping.active.is_(True))
                .order_by(PlatformStorageMapping.id)
                .with_for_update(of=PlatformStorageMapping)
            ).all()
        )
        return platform, root, mappings

    @begin_session
    def get_detection_context(
        self,
        platform_id: int,
        storage_root_id: int,
        *,
        session: Session = None,  # type: ignore
    ) -> LegacyDetectionContext:
        platform, root, mappings = self._lock_context(
            session, platform_id, storage_root_id
        )
        mapping = next(
            (item for item in mappings if item.platform_id == platform_id), None
        )
        return LegacyDetectionContext(
            platform_id=platform.id,
            storage_root_id=root.id,
            fs_slug=platform.fs_slug,
            container_path=root.container_path,
            root_active=root.active,
            observed_mapping_id=mapping.id if mapping is not None else None,
            observed_mapping_version=mapping.version if mapping is not None else None,
        )

    def validate_detection_request(
        self, platform_id: int, storage_root_id: int
    ) -> None:
        self.get_detection_context(platform_id, storage_root_id)

    @staticmethod
    def _mapping_identity(
        mappings: list[PlatformStorageMapping], platform_id: int
    ) -> tuple[int | None, int | None]:
        mapping = next(
            (item for item in mappings if item.platform_id == platform_id), None
        )
        if mapping is None:
            return None, None
        return mapping.id, mapping.version

    @staticmethod
    def _paths_overlap(first: str, second: str) -> bool:
        first_path = PurePosixPath(first)
        second_path = PurePosixPath(second)
        return (
            first_path == second_path
            or first_path in second_path.parents
            or second_path in first_path.parents
        )

    @begin_session
    def save_detection_result(
        self,
        context: LegacyDetectionContext,
        outcome: LegacyDetectionOutcome,
        *,
        actor_user_id: int,
        now: datetime | None = None,
        session: Session = None,  # type: ignore
    ) -> LegacyDetectionResult:
        platform, root, mappings = self._lock_context(
            session, context.platform_id, context.storage_root_id
        )
        mapping_id, mapping_version = self._mapping_identity(
            mappings, context.platform_id
        )
        if (
            platform.fs_slug != context.fs_slug
            or root.active != context.root_active
            or mapping_id != context.observed_mapping_id
            or mapping_version != context.observed_mapping_version
        ):
            raise LegacyDetectionResultError(
                "legacy_detection_stale", platform_id=context.platform_id
            )
        if (
            outcome.platform_id != context.platform_id
            or outcome.storage_root_id != context.storage_root_id
        ):
            raise LegacyDetectionResultError(
                "legacy_detection_cross_platform",
                platform_id=context.platform_id,
            )
        try:
            LegacyDetectionState(outcome.state)
        except ValueError:
            raise LegacyDetectionResultError(
                "legacy_detection_invalid_state",
                platform_id=context.platform_id,
            ) from None

        final = outcome
        problem_code: str | None = None
        if mapping_id is not None:
            problem_code = "active_mapping_conflict"
        elif outcome.proposed_relative_path is not None:
            for mapping in mappings:
                if (
                    mapping.storage_root_id == context.storage_root_id
                    and self._paths_overlap(
                        outcome.proposed_relative_path, mapping.relative_path
                    )
                ):
                    problem_code = "mapping_overlap"
                    break
        if problem_code is not None:
            final = replace(
                outcome,
                state=LegacyDetectionState.CONFLICT.value,
                selectable=False,
                safe_problem_code=problem_code,
                source_fingerprint=None,
            )

        completed_at = now or datetime.now(timezone.utc)
        identity_digests = tuple(final.source_identity_digests)
        if final.selectable:
            valid_identity_evidence = (
                not final.lower_bound
                and final.observed_files > 0
                and final.observed_identity_count == final.observed_files
                and len(identity_digests) == final.observed_files
                and all(
                    type(digest) is bytes
                    and len(digest) == hashlib.sha256().digest_size
                    for digest in identity_digests
                )
                and identity_digests == tuple(sorted(identity_digests))
                and len(set(identity_digests)) == len(identity_digests)
            )
            if not valid_identity_evidence:
                raise LegacyDetectionResultError(
                    "legacy_detection_invalid_identity_evidence",
                    platform_id=context.platform_id,
                )
        result = LegacyDetectionResult(
            platform_id=context.platform_id,
            storage_root_id=context.storage_root_id,
            state=final.state,
            proposed_relative_path=final.proposed_relative_path,
            observed_files=final.observed_files,
            observed_bytes=final.observed_bytes,
            lower_bound=final.lower_bound,
            selectable=final.selectable,
            safe_problem_code=final.safe_problem_code,
            observed_mapping_id=mapping_id,
            source_fingerprint=final.source_fingerprint,
            observed_mapping_version=mapping_version,
            version=1,
            actor_user_id=actor_user_id,
            expires_at=completed_at + timedelta(hours=LEGACY_DETECTION_TTL_HOURS),
            completed_at=completed_at,
        )
        result.source_identities = (
            [
                LegacyDetectionSourceIdentity(identity_digest=digest.hex())
                for digest in identity_digests
            ]
            if final.selectable
            else []
        )
        session.add(result)
        session.flush()
        return result
