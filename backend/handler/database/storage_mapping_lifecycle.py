"""Mapping changes, removal safeguards, and audit pagination."""

import base64
import binascii
import json
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from decorators.database import begin_session
from exceptions.storage_exceptions import (
    DuplicateStorageMappingError,
    InvalidStorageCursorError,
    MissingPlatformStorageMappingError,
    StaleStorageMappingVersionError,
    StorageMappingConsequencesChangedError,
)
from models.rom import Rom, RomFile
from models.storage import (
    PlatformStorageMapping,
    StorageMappingAudit,
    StorageMappingAuditAction,
    StorageRoot,
)


@dataclass(frozen=True, slots=True)
class MappingRemovalConsequences:
    mapping_id: int
    platform_id: int
    mapping_version: int
    retained_visible_unreachable_catalog_count: int
    preserves_metadata: bool = True
    preserves_saves: bool = True
    preserves_states: bool = True
    preserves_play_history: bool = True
    source_immutable: bool = True
    mapping_revision_invalidated: bool = False
    cancels_mapping_work_at_safe_boundaries: bool = True


@dataclass(frozen=True, slots=True)
class MappingRemovalResult:
    mapping: PlatformStorageMapping
    consequences: MappingRemovalConsequences

    @property
    def active(self) -> bool:
        return self.mapping.active

    @property
    def version(self) -> int:
        return self.mapping.version


class StorageMappingLifecycle:
    """Manage versioned mapping changes and preserve catalog consequences."""

    if TYPE_CHECKING:

        @staticmethod
        def _lock_platform(session: Session, platform_id: int) -> None: ...

        @staticmethod
        def _load_and_validate(
            session: Session,
            storage_root_id: int,
            relative_path: str,
            exclude_mapping_id: int | None = None,
        ) -> tuple[StorageRoot, str]: ...

        @staticmethod
        def _snapshot(mapping: PlatformStorageMapping) -> dict[str, object]: ...

        @staticmethod
        def _append_audit(
            session: Session,
            mapping: PlatformStorageMapping,
            action: StorageMappingAuditAction,
            old: dict[str, object] | None,
            new: dict[str, object] | None,
            actor_user_id: int,
            actor_display_name: str,
        ) -> None: ...

    @classmethod
    def _load_mapping_for_change(
        cls, session: Session, mapping_id: int
    ) -> PlatformStorageMapping:
        platform_id = session.scalar(
            select(PlatformStorageMapping.platform_id).where(
                PlatformStorageMapping.id == mapping_id
            )
        )
        if platform_id is None:
            raise MissingPlatformStorageMappingError(0)
        cls._lock_platform(session, platform_id)
        session.scalars(
            select(StorageRoot)
            .where(StorageRoot.active.is_(True))
            .order_by(StorageRoot.id)
            .with_for_update()
        ).all()
        mappings = session.scalars(
            select(PlatformStorageMapping)
            .order_by(PlatformStorageMapping.id)
            .with_for_update(of=PlatformStorageMapping)
        ).all()
        mapping = next(
            (item for item in mappings if item.id == mapping_id),
            None,
        )
        if mapping is None:
            raise MissingPlatformStorageMappingError(platform_id)
        return mapping

    @staticmethod
    def _check_version(mapping: PlatformStorageMapping, expected_version: int) -> None:
        if mapping.version != expected_version:
            raise StaleStorageMappingVersionError(mapping.id, mapping.version)

    @begin_session
    def update_mapping(
        self,
        mapping_id: int,
        storage_root_id: int,
        relative_path: str,
        *,
        expected_version: int,
        actor_user_id: int,
        actor_display_name: str,
        session: Session = None,  # type: ignore
    ) -> PlatformStorageMapping:
        mapping = self._load_mapping_for_change(session, mapping_id)
        self._check_version(mapping, expected_version)
        if not mapping.active:
            raise MissingPlatformStorageMappingError(mapping.platform_id)
        _, relative_path = self._load_and_validate(
            session,
            storage_root_id,
            relative_path,
            exclude_mapping_id=mapping.id,
        )
        old = self._snapshot(mapping)
        mapping.storage_root_id = storage_root_id
        mapping.relative_path = relative_path
        mapping.version += 1
        session.flush()
        self._append_audit(
            session,
            mapping,
            StorageMappingAuditAction.UPDATE,
            old,
            self._snapshot(mapping),
            actor_user_id,
            actor_display_name,
        )
        return mapping

    def _set_inactive(
        self,
        session: Session,
        mapping_id: int,
        expected_version: int,
        actor_user_id: int,
        actor_display_name: str,
        action: StorageMappingAuditAction,
    ) -> PlatformStorageMapping:
        mapping = self._load_mapping_for_change(session, mapping_id)
        self._check_version(mapping, expected_version)
        if not mapping.active:
            raise MissingPlatformStorageMappingError(mapping.platform_id)
        old = self._snapshot(mapping)
        mapping.active = False
        mapping.version += 1
        session.flush()
        self._append_audit(
            session,
            mapping,
            action,
            old,
            self._snapshot(mapping),
            actor_user_id,
            actor_display_name,
        )
        return mapping

    @begin_session
    def deactivate_mapping(
        self,
        mapping_id: int,
        *,
        expected_version: int,
        actor_user_id: int,
        actor_display_name: str,
        session: Session = None,  # type: ignore
    ) -> PlatformStorageMapping:
        return self._set_inactive(
            session,
            mapping_id,
            expected_version,
            actor_user_id,
            actor_display_name,
            StorageMappingAuditAction.DEACTIVATE,
        )

    @staticmethod
    def _mapping_removal_consequences(
        session: Session,
        mapping: PlatformStorageMapping,
        *,
        mapping_revision_invalidated: bool = False,
    ) -> MappingRemovalConsequences:
        count = session.scalar(
            select(func.count(Rom.id)).where(Rom.platform_id == mapping.platform_id)
        )
        return MappingRemovalConsequences(
            mapping_id=mapping.id,
            platform_id=mapping.platform_id,
            mapping_version=mapping.version,
            retained_visible_unreachable_catalog_count=count or 0,
            mapping_revision_invalidated=mapping_revision_invalidated,
        )

    @begin_session
    def preview_mapping_removal(
        self,
        mapping_id: int,
        *,
        expected_version: int,
        session: Session = None,  # type: ignore
    ) -> MappingRemovalConsequences:
        mapping = self._load_mapping_for_change(session, mapping_id)
        self._check_version(mapping, expected_version)
        if not mapping.active:
            raise MissingPlatformStorageMappingError(mapping.platform_id)
        return self._mapping_removal_consequences(session, mapping)

    @begin_session
    def remove_mapping(
        self,
        mapping_id: int,
        *,
        expected_version: int,
        actor_user_id: int,
        actor_display_name: str,
        expected_unreachable_catalog_count: int | None = None,
        session: Session = None,  # type: ignore
    ) -> MappingRemovalResult:
        mapping = self._load_mapping_for_change(session, mapping_id)
        self._check_version(mapping, expected_version)
        if not mapping.active:
            raise MissingPlatformStorageMappingError(mapping.platform_id)
        roms = list(
            session.scalars(
                select(Rom)
                .where(Rom.platform_id == mapping.platform_id)
                .order_by(Rom.id)
                .with_for_update(of=Rom)
            ).all()
        )
        rom_ids = [rom.id for rom in roms]
        if rom_ids:
            session.scalars(
                select(RomFile)
                .where(RomFile.rom_id.in_(rom_ids))
                .order_by(RomFile.id)
                .with_for_update(of=RomFile)
            ).all()
        current_count = len(rom_ids)
        if (
            expected_unreachable_catalog_count is not None
            and current_count != expected_unreachable_catalog_count
        ):
            raise StorageMappingConsequencesChangedError(mapping.id, current_count)

        old = self._snapshot(mapping)
        mapping.active = False
        mapping.version += 1
        if rom_ids:
            session.execute(
                update(Rom).where(Rom.id.in_(rom_ids)).values(missing_from_fs=True)
            )
            session.execute(
                update(RomFile)
                .where(RomFile.rom_id.in_(rom_ids))
                .values(missing_from_fs=True)
            )
        session.flush()
        self._append_audit(
            session,
            mapping,
            StorageMappingAuditAction.REMOVE,
            old,
            self._snapshot(mapping),
            actor_user_id,
            actor_display_name,
        )
        consequences = self._mapping_removal_consequences(
            session, mapping, mapping_revision_invalidated=True
        )
        return MappingRemovalResult(mapping=mapping, consequences=consequences)

    @begin_session
    def reactivate_mapping(
        self,
        mapping_id: int,
        *,
        expected_version: int,
        actor_user_id: int,
        actor_display_name: str,
        session: Session = None,  # type: ignore
    ) -> PlatformStorageMapping:
        mapping = self._load_mapping_for_change(session, mapping_id)
        self._check_version(mapping, expected_version)
        if mapping.active:
            raise DuplicateStorageMappingError(
                mapping.platform_id, mapping.storage_root_id
            )
        self._load_and_validate(
            session,
            mapping.storage_root_id,
            mapping.relative_path,
            exclude_mapping_id=mapping.id,
        )
        old = self._snapshot(mapping)
        mapping.active = True
        mapping.version += 1
        session.flush()
        self._append_audit(
            session,
            mapping,
            StorageMappingAuditAction.ACTIVATE,
            old,
            self._snapshot(mapping),
            actor_user_id,
            actor_display_name,
        )
        return mapping

    @staticmethod
    def _audit_filter_key(
        platform_id: int | None, mapping_id: int | None, action: str | None
    ) -> list[object]:
        return [platform_id, mapping_id, action]

    @begin_session
    def list_mapping_audits(
        self,
        *,
        platform_id: int | None = None,
        mapping_id: int | None = None,
        action: str | None = None,
        cursor: str | None = None,
        limit: int = 50,
        session: Session = None,  # type: ignore
    ) -> tuple[list[StorageMappingAudit], str | None]:
        if limit < 1 or limit > 100:
            raise InvalidStorageCursorError
        query = select(StorageMappingAudit)
        if platform_id is not None:
            query = query.where(StorageMappingAudit.platform_id == platform_id)
        if mapping_id is not None:
            query = query.where(StorageMappingAudit.mapping_id == mapping_id)
        if action is not None:
            if action not in {item.value for item in StorageMappingAuditAction}:
                raise InvalidStorageCursorError
            query = query.where(StorageMappingAudit.action == action)
        if cursor is not None and len(cursor) > 2048:
            raise InvalidStorageCursorError
        if cursor is not None:
            try:
                payload = json.loads(
                    base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
                )
                if payload["v"] != 1 or payload["f"] != self._audit_filter_key(
                    platform_id, mapping_id, action
                ):
                    raise ValueError
                created_at = datetime.fromisoformat(payload["t"])
                audit_id = int(payload["i"])
            except (
                binascii.Error,
                KeyError,
                TypeError,
                ValueError,
                UnicodeError,
                json.JSONDecodeError,
            ):
                raise InvalidStorageCursorError from None
            query = query.where(
                or_(
                    StorageMappingAudit.created_at < created_at,
                    and_(
                        StorageMappingAudit.created_at == created_at,
                        StorageMappingAudit.id < audit_id,
                    ),
                )
            )
        rows = session.scalars(
            query.order_by(
                StorageMappingAudit.created_at.desc(), StorageMappingAudit.id.desc()
            ).limit(limit + 1)
        ).all()
        page = list(rows[:limit])
        next_cursor = None
        if len(rows) > limit:
            last = page[-1]
            payload = {
                "v": 1,
                "f": self._audit_filter_key(platform_id, mapping_id, action),
                "t": last.created_at.isoformat(),
                "i": last.id,
            }
            next_cursor = base64.urlsafe_b64encode(
                json.dumps(payload, separators=(",", ":")).encode("utf-8")
            ).decode("ascii")
        return page, next_cursor
