from pathlib import Path, PurePath

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from decorators.database import begin_session
from exceptions.storage_exceptions import (
    DuplicateStorageMappingError,
    InvalidRelativePathError,
    MissingPlatformStorageMappingError,
    MissingStoragePlatformError,
    MissingStorageRootError,
    StorageMappingOverlapError,
    StoragePersistenceError,
    StorageResolutionError,
    UnsafeSymlinkError,
    UnsafeWritableRootError,
)
from handler.filesystem.storage_resolver import (
    check_storage_root_health,
    normalize_relative_path,
    resolve_directory,
)
from models.platform import Platform
from models.storage import (
    EXTERNAL_READ_ONLY_MODE,
    PlatformStorageMapping,
    StorageMappingAudit,
    StorageMappingAuditAction,
    StorageRoot,
)

from .base_handler import DBBaseHandler
from .storage_mapping_lifecycle import (
    MappingRemovalConsequences as MappingRemovalConsequences,
)
from .storage_mapping_lifecycle import MappingRemovalResult as MappingRemovalResult
from .storage_mapping_lifecycle import (
    StorageMappingLifecycle,
)


class DBStorageHandler(StorageMappingLifecycle, DBBaseHandler):
    _MAPPING_UNIQUE_CONSTRAINTS = {
        "uq_platform_storage_mappings_root_relative_path",
    }

    @classmethod
    def _is_mapping_unique_violation(cls, error: IntegrityError) -> bool:
        diagnostic = getattr(error.orig, "diag", None)
        constraint_name = getattr(diagnostic, "constraint_name", None)
        if constraint_name is not None:
            return constraint_name in cls._MAPPING_UNIQUE_CONSTRAINTS
        errno = getattr(error.orig, "errno", None)
        if errno != 1062:
            return False
        message = str(error.orig)
        return any(name in message for name in cls._MAPPING_UNIQUE_CONSTRAINTS)

    @begin_session
    def get_roots(
        self,
        *,
        session: Session = None,  # type: ignore
    ) -> list[StorageRoot]:
        return list(session.scalars(select(StorageRoot).order_by(StorageRoot.id)).all())

    @begin_session
    def get_root(
        self,
        storage_root_id: int,
        *,
        session: Session = None,  # type: ignore
    ) -> StorageRoot:
        root = session.get(StorageRoot, storage_root_id)
        if root is None:
            raise MissingStorageRootError(storage_root_id)
        return root

    @begin_session
    def register_root(
        self,
        name: str,
        container_path: str,
        *,
        mode: str = EXTERNAL_READ_ONLY_MODE,
        session: Session = None,  # type: ignore
    ) -> StorageRoot:
        path = Path(container_path)
        if not path.is_absolute():
            raise InvalidRelativePathError

        root = StorageRoot(
            name=name,
            container_path=str(path),
            mode=EXTERNAL_READ_ONLY_MODE,
            active=True,
        )
        check_storage_root_health(root)
        if not root.reachable:
            if root.safe_error and "symbolic link" in root.safe_error:
                raise UnsafeSymlinkError
            raise MissingStorageRootError(0)
        if not root.readable:
            raise StorageResolutionError("Storage root is not readable")
        if not root.non_writable:
            raise UnsafeWritableRootError(0)

        session.add(root)
        session.flush()
        return root

    @staticmethod
    def _load_and_validate(
        session: Session,
        storage_root_id: int,
        relative_path: str,
        exclude_mapping_id: int | None = None,
    ) -> tuple[StorageRoot, str]:
        relative_path = normalize_relative_path(relative_path, allow_root=True)
        roots = session.scalars(
            select(StorageRoot)
            .where(StorageRoot.active.is_(True))
            .order_by(StorageRoot.id)
            .with_for_update()
        ).all()
        root = next((item for item in roots if item.id == storage_root_id), None)
        if root is None:
            raise MissingStorageRootError(storage_root_id)

        candidate = resolve_directory(root, relative_path)
        mappings = session.scalars(
            select(PlatformStorageMapping)
            .where(PlatformStorageMapping.active.is_(True))
            .order_by(PlatformStorageMapping.id)
            .options(selectinload(PlatformStorageMapping.storage_root))
            .with_for_update(of=PlatformStorageMapping)
        ).all()
        if exclude_mapping_id is not None:
            mappings = [
                mapping for mapping in mappings if mapping.id != exclude_mapping_id
            ]
        for mapping in mappings:
            if mapping.storage_root.active:
                existing = resolve_directory(
                    mapping.storage_root, mapping.relative_path
                )
                if (
                    candidate == existing
                    or candidate in existing.parents
                    or existing in candidate.parents
                ):
                    raise StorageMappingOverlapError(
                        storage_root_id,
                        platform_id=mapping.platform_id,
                        mapping_id=mapping.id,
                    )
        return root, relative_path

    @begin_session
    def save_mapping(
        self,
        platform_id: int,
        storage_root_id: int,
        relative_path: str,
        session: Session = None,  # type: ignore
    ) -> PlatformStorageMapping:
        platform_exists = session.scalar(
            select(Platform.id)
            .where(Platform.id == platform_id)
            .with_for_update(of=Platform)
        )
        if platform_exists is None:
            raise MissingStoragePlatformError(platform_id)
        _, relative_path = self._load_and_validate(
            session, storage_root_id, relative_path
        )
        # Re-load under the same root lock immediately before persistence.
        self._load_and_validate(session, storage_root_id, relative_path)
        mapping = PlatformStorageMapping(
            platform_id=platform_id,
            storage_root_id=storage_root_id,
            relative_path=relative_path,
        )
        session.add(mapping)
        try:
            session.flush()
        except IntegrityError as error:
            if self._is_mapping_unique_violation(error):
                raise DuplicateStorageMappingError(
                    platform_id, storage_root_id
                ) from error
            raise StoragePersistenceError from error
        return mapping

    @staticmethod
    def _lock_platform(session: Session, platform_id: int) -> None:
        platform_exists = session.scalar(
            select(Platform.id)
            .where(Platform.id == platform_id)
            .with_for_update(of=Platform)
        )
        if platform_exists is None:
            raise MissingStoragePlatformError(platform_id)

    @staticmethod
    def _snapshot(mapping: PlatformStorageMapping) -> dict[str, object]:
        return {
            "storage_root_id": mapping.storage_root_id,
            "relative_path": mapping.relative_path,
            "version": mapping.version,
            "active": mapping.active,
        }

    @staticmethod
    def _append_audit(
        session: Session,
        mapping: PlatformStorageMapping,
        action: StorageMappingAuditAction,
        old: dict[str, object] | None,
        new: dict[str, object] | None,
        actor_user_id: int,
        actor_display_name: str,
    ) -> None:
        old = old or {}
        new = new or {}
        session.add(
            StorageMappingAudit(
                actor_user_id=actor_user_id,
                actor_display_name=actor_display_name[:255],
                platform_id=mapping.platform_id,
                mapping_id=mapping.id,
                action=action.value,
                old_storage_root_id=old.get("storage_root_id"),
                old_relative_path=old.get("relative_path"),
                old_version=old.get("version"),
                old_active=old.get("active"),
                new_storage_root_id=new.get("storage_root_id"),
                new_relative_path=new.get("relative_path"),
                new_version=new.get("version"),
                new_active=new.get("active"),
            )
        )
        session.flush()

    @begin_session
    def list_active_mappings(
        self,
        platform_id: int,
        *,
        session: Session = None,  # type: ignore
    ) -> list[PlatformStorageMapping]:
        """Return every active platform mapping in stable mapping-id order."""
        return list(
            session.scalars(
                select(PlatformStorageMapping)
                .where(
                    PlatformStorageMapping.platform_id == platform_id,
                    PlatformStorageMapping.active.is_(True),
                )
                .options(selectinload(PlatformStorageMapping.storage_root))
                .order_by(PlatformStorageMapping.id)
            ).all()
        )

    def get_active_mapping(self, platform_id: int) -> PlatformStorageMapping:
        mappings = self.list_active_mappings(platform_id)
        if not mappings:
            raise MissingPlatformStorageMappingError(platform_id)
        return mappings[0]

    def path_mapping(
        self,
        platform_id: int,
        full_path: str,
        *,
        session: Session = None,  # type: ignore
    ) -> PlatformStorageMapping:
        """Resolve one known catalog path to its owning active mapping.

        A platform may have several direct Games folders. The longest matching
        root-relative path is the sole owner because mapping overlap is rejected
        at persistence time.
        """
        parts = PurePath(full_path).parts
        relative_path = PurePath(*parts).as_posix() if parts else ""
        matches = [
            mapping
            for mapping in self.list_active_mappings(platform_id, session=session)
            if relative_path == mapping.relative_path
            or relative_path.startswith(f"{mapping.relative_path}/")
        ]
        if not matches:
            raise MissingPlatformStorageMappingError(platform_id)
        return max(
            matches,
            key=lambda mapping: (
                len(PurePath(mapping.relative_path).parts),
                mapping.id,
            ),
        )

    @begin_session
    def get_mapping(
        self,
        mapping_id: int,
        *,
        lock: bool = False,
        session: Session = None,  # type: ignore
    ) -> PlatformStorageMapping:
        from handler.database.scan_write_fence import current_scan_write_context

        scan_lock = lock and current_scan_write_context() is not None
        if scan_lock:
            from handler.database.catalog_platform_fence import (
                lock_catalog_platforms,
                lock_catalog_storage_roots,
            )

            scope = session.execute(
                select(
                    PlatformStorageMapping.platform_id,
                    PlatformStorageMapping.storage_root_id,
                ).where(PlatformStorageMapping.id == mapping_id)
            ).one_or_none()
            if scope is None:
                raise MissingPlatformStorageMappingError(0)
            lock_catalog_platforms(session, (scope.platform_id,), shared=True)
            lock_catalog_storage_roots(session, (scope.storage_root_id,), shared=True)
        query = (
            select(PlatformStorageMapping)
            .where(PlatformStorageMapping.id == mapping_id)
            .options(selectinload(PlatformStorageMapping.storage_root))
        )
        if scan_lock:
            query = query.options(selectinload(PlatformStorageMapping.platform))
        if lock:
            query = query.with_for_update().execution_options(populate_existing=True)
        mapping = session.scalar(query)
        if mapping is None:
            raise MissingPlatformStorageMappingError(0)
        if scan_lock and (mapping.platform_id, mapping.storage_root_id) != tuple(scope):
            from handler.database.catalog_rom_fence import CatalogFenceUnavailable

            raise CatalogFenceUnavailable("Mapping scope changed while locking")
        return mapping

    @begin_session
    def test_mapping(
        self,
        platform_id: int,
        storage_root_id: int,
        relative_path: str,
        *,
        exclude_mapping_id: int | None = None,
        session: Session = None,  # type: ignore
    ) -> PlatformStorageMapping:
        self._lock_platform(session, platform_id)
        _, relative_path = self._load_and_validate(
            session,
            storage_root_id,
            relative_path,
            exclude_mapping_id=exclude_mapping_id,
        )
        return PlatformStorageMapping(
            platform_id=platform_id,
            storage_root_id=storage_root_id,
            relative_path=relative_path,
            active=True,
            version=1,
        )

    @classmethod
    def _create_mapping_record(
        cls,
        session: Session,
        platform_id: int,
        storage_root_id: int,
        relative_path: str,
    ) -> PlatformStorageMapping:
        mapping = PlatformStorageMapping(
            platform_id=platform_id,
            storage_root_id=storage_root_id,
            relative_path=relative_path,
            active=True,
            version=1,
        )
        session.add(mapping)
        try:
            session.flush()
        except IntegrityError as error:
            if cls._is_mapping_unique_violation(error):
                raise DuplicateStorageMappingError(
                    platform_id, storage_root_id
                ) from error
            raise StoragePersistenceError from error
        return mapping

    @begin_session
    def create_mapping(
        self,
        platform_id: int,
        storage_root_id: int,
        relative_path: str,
        *,
        actor_user_id: int,
        actor_display_name: str,
        session: Session = None,  # type: ignore
    ) -> PlatformStorageMapping:
        self._lock_platform(session, platform_id)
        _, relative_path = self._load_and_validate(
            session, storage_root_id, relative_path
        )
        mapping = self._create_mapping_record(
            session, platform_id, storage_root_id, relative_path
        )
        self._append_audit(
            session,
            mapping,
            StorageMappingAuditAction.CREATE,
            None,
            self._snapshot(mapping),
            actor_user_id,
            actor_display_name,
        )
        return mapping
