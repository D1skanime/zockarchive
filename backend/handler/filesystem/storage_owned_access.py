"""Descriptor-bound writes to application-owned storage."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import BinaryIO, Self

from exceptions.storage_exceptions import StorageResolutionError
from handler.filesystem.owned_publication import (
    PreparedOwnedFile,
    PreparedOwnedReplace,
    _OwnedStagedPublication,
    open_replacement_temporary,
    serialized_owned_write,
)
from handler.filesystem.owned_writer_domain import owned_writer_domain
from handler.filesystem.storage_access_core import (
    ReadCapability,
    _bounded_open_error,
    _open_root,
    _open_target,
    _write_all,
)
from handler.filesystem.storage_policy import (
    OwnedStorageDescriptor,
    StorageOperation,
    StoragePolicy,
)
from handler.filesystem.storage_resolver import normalize_relative_path


class OwnedRead(ReadCapability):
    pass


class _OwnedMutationCapability:
    __slots__ = ("_parent_descriptor", "_name")

    def __init__(self, parent_descriptor: int, name: str) -> None:
        self._parent_descriptor: int | None = parent_descriptor
        self._name = name

    def __enter__(self) -> Self:
        self._require_parent()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def _require_parent(self) -> int:
        if self._parent_descriptor is None:
            raise StorageResolutionError("Storage capability is closed")
        return self._parent_descriptor

    def close(self) -> None:
        if self._parent_descriptor is not None:
            os.close(self._parent_descriptor)
            self._parent_descriptor = None


class OwnedCreate(_OwnedMutationCapability):
    def __init__(self, parent_descriptor, name, *, storage=None, relative_path=None):
        super().__init__(parent_descriptor, name)
        self._storage = storage
        self._relative_path = relative_path

    def prepare_binary_file(self) -> PreparedOwnedFile:
        return PreparedOwnedFile(
            self._require_parent(),
            self._name,
            storage=self._storage,
            relative_path=self._relative_path,
        )

    @contextmanager
    def subprocess_file(self) -> Iterator[int]:
        publication = _OwnedStagedPublication(self._require_parent(), self._name)
        try:
            yield publication.descriptor
        except BaseException:
            publication.abort()
            raise
        publication.publish()

    @contextmanager
    def binary_file(self) -> Iterator[BinaryIO]:
        publication = _OwnedStagedPublication(self._require_parent(), self._name)
        try:
            file = os.fdopen(publication.descriptor, "w+b", closefd=False)
        except OSError as error:
            publication.abort()
            raise _bounded_open_error(error) from error
        try:
            yield file
        except BaseException:
            try:
                file.close()
            except OSError:
                pass
            publication.abort()
            raise
        try:
            file.flush()
            file.close()
        except OSError as error:
            try:
                file.close()
            except OSError:
                pass
            publication.abort()
            raise _bounded_open_error(error) from error
        publication.publish()

    def create(self, content: bytes) -> None:
        publication = _OwnedStagedPublication(self._require_parent(), self._name)
        try:
            _write_all(publication.descriptor, content)
        except OSError as error:
            publication.abort()
            raise _bounded_open_error(error) from error
        publication.publish()


class OwnedReplace(_OwnedMutationCapability):
    def __init__(self, parent_descriptor, name, *, storage=None, relative_path=None):
        super().__init__(parent_descriptor, name)
        self._storage = storage
        self._relative_path = relative_path

    def prepare_binary_file(self):
        return PreparedOwnedReplace(
            self._require_parent(),
            self._name,
            storage=self._storage,
            relative_path=self._relative_path,
        )

    @contextmanager
    def binary_file(self, *, unique=False) -> Iterator[BinaryIO]:
        parent = self._require_parent()
        temporary = ""
        descriptor: int | None = None
        created = False
        try:
            descriptor, temporary = open_replacement_temporary(
                parent, self._name, os.O_RDWR, unique=unique
            )
            created = True
            with os.fdopen(descriptor, "w+b", closefd=False) as file:
                yield file
                file.flush()
                os.fsync(descriptor)
            os.close(descriptor)
            descriptor = None
            with owned_writer_domain():
                os.replace(temporary, self._name, src_dir_fd=parent, dst_dir_fd=parent)
                os.fsync(parent)
        except BaseException:
            if descriptor is not None:
                os.close(descriptor)
            if created:
                try:
                    os.unlink(temporary, dir_fd=parent)
                except OSError:
                    pass
            raise

    def replace(self, content: bytes, *, unique=False) -> None:
        parent = self._require_parent()
        temporary = ""
        descriptor: int | None = None
        created = False
        try:
            descriptor, temporary = open_replacement_temporary(
                parent, self._name, os.O_WRONLY, unique=unique
            )
            created = True
            _write_all(descriptor, content)
            os.fsync(descriptor)
            os.close(descriptor)
            descriptor = None
            with owned_writer_domain():
                os.replace(temporary, self._name, src_dir_fd=parent, dst_dir_fd=parent)
                os.fsync(parent)
        except OSError as error:
            if descriptor is not None:
                os.close(descriptor)
            if created:
                try:
                    os.unlink(temporary, dir_fd=parent)
                except OSError:
                    pass
            raise _bounded_open_error(error) from error


class OwnedDelete(_OwnedMutationCapability):
    @serialized_owned_write
    def delete(self) -> None:
        try:
            os.unlink(self._name, dir_fd=self._require_parent())
            os.fsync(self._require_parent())
        except OSError as error:
            raise _bounded_open_error(error) from error


class OwnedDirectory(_OwnedMutationCapability):
    def mkdir(self) -> None:
        try:
            os.mkdir(self._name, mode=0o755, dir_fd=self._require_parent())
            os.fsync(self._require_parent())
        except OSError as error:
            raise _bounded_open_error(error) from error

    def rmdir(self) -> None:
        try:
            os.rmdir(self._name, dir_fd=self._require_parent())
        except OSError as error:
            raise _bounded_open_error(error) from error


_OWNED_CAPABILITIES = {
    StorageOperation.READ: OwnedRead,
    StorageOperation.CREATE: OwnedCreate,
    StorageOperation.OVERWRITE: OwnedReplace,
    StorageOperation.DELETE: OwnedDelete,
    StorageOperation.MKDIR: OwnedDirectory,
}


def _open_owned_parent(
    storage: OwnedStorageDescriptor, relative_path: str
) -> tuple[int, str]:
    components = relative_path.split("/")
    name = components.pop()
    parent_path = "/".join(components)
    parent = (
        _open_target(storage, parent_path, directory=True)
        if parent_path
        else _open_root(storage)
    )
    return parent, name


def open_owned_access(
    storage: OwnedStorageDescriptor, operation: StorageOperation, raw_relative_path: str
) -> OwnedRead | OwnedCreate | OwnedReplace | OwnedDelete | OwnedDirectory:
    """Authorize one closed owned operation without exposing ambient paths."""
    if not isinstance(storage, OwnedStorageDescriptor):
        raise TypeError("a trusted owned storage descriptor is required")
    if storage._root_path is None:
        raise TypeError("a composition-bound owned storage descriptor is required")
    if operation not in _OWNED_CAPABILITIES:
        StoragePolicy.authorize(operation, storage)
    StoragePolicy.authorize(operation, storage)
    relative_path = normalize_relative_path(raw_relative_path)
    capability_type = _OWNED_CAPABILITIES[operation]
    if capability_type is OwnedRead:
        return OwnedRead(_open_target(storage, relative_path, directory=False))
    parent, name = _open_owned_parent(storage, relative_path)
    if capability_type in (OwnedCreate, OwnedReplace):
        return capability_type(
            parent, name, storage=storage, relative_path=relative_path
        )
    return capability_type(parent, name)
