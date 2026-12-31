"""Descriptor-relative filesystem access and capability lifecycle."""

from __future__ import annotations

import errno
import os
import stat as stat_module
from collections.abc import Iterator
from contextlib import contextmanager
from typing import BinaryIO, Self

from exceptions.storage_exceptions import (
    MissingStorageRootError,
    MissingStorageTargetError,
    NonDirectoryStorageTargetError,
    StorageResolutionError,
    UnreadableStorageTargetError,
    UnsafeSymlinkError,
)
from handler.filesystem.storage_policy import (
    ExternalStorageDescriptor,
    OwnedStorageDescriptor,
)

_BASE_FLAGS = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW


def _bounded_open_error(
    error: OSError, *, root: bool = False
) -> StorageResolutionError:
    if error.errno == errno.ELOOP:
        return UnsafeSymlinkError()
    if error.errno in {errno.EACCES, errno.EPERM}:
        return UnreadableStorageTargetError()
    if error.errno in {errno.ENOENT, errno.ENOTDIR}:
        return MissingStorageRootError(0) if root else MissingStorageTargetError()
    return StorageResolutionError("Storage target is not accessible")


def _write_all(descriptor: int, content: bytes) -> None:
    remaining = memoryview(content)
    while remaining:
        try:
            written = os.write(descriptor, remaining)
        except InterruptedError:
            continue
        if written <= 0 or written > len(remaining):
            raise OSError(errno.EIO, "Storage write did not make valid progress")
        remaining = remaining[written:]


def _root_path(
    storage_root: ExternalStorageDescriptor | OwnedStorageDescriptor,
) -> str:
    if storage_root._root_path is None:
        raise TypeError("a bound storage descriptor is required")
    return str(storage_root._root_path)


def _open_root(
    storage_root: ExternalStorageDescriptor | OwnedStorageDescriptor,
) -> int:
    try:
        descriptor = os.open(_root_path(storage_root), _BASE_FLAGS | os.O_DIRECTORY)
    except OSError as error:
        if error.errno == errno.ENOTDIR:
            try:
                if stat_module.S_ISLNK(os.lstat(_root_path(storage_root)).st_mode):
                    raise UnsafeSymlinkError() from error
            except FileNotFoundError:
                pass
        raise _bounded_open_error(error, root=True) from error
    if not stat_module.S_ISDIR(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        root_id = (
            storage_root.root_id
            if isinstance(storage_root, ExternalStorageDescriptor)
            else 0
        )
        raise MissingStorageRootError(root_id)
    return descriptor


def _open_target(
    storage_root: ExternalStorageDescriptor | OwnedStorageDescriptor,
    relative_path: str,
    *,
    directory: bool | None,
) -> int:
    current = _open_root(storage_root)
    if not relative_path:
        if directory:
            return current
        os.close(current)
        raise MissingStorageTargetError()
    components = relative_path.split("/")
    try:
        for index, component in enumerate(components):
            final = index == len(components) - 1
            flags = _BASE_FLAGS
            if not final or directory is True:
                flags |= os.O_DIRECTORY
            try:
                following = os.open(component, flags, dir_fd=current)
            except OSError as error:
                if error.errno == errno.ENOTDIR:
                    try:
                        metadata = os.stat(
                            component, dir_fd=current, follow_symlinks=False
                        )
                        if stat_module.S_ISLNK(metadata.st_mode):
                            raise UnsafeSymlinkError() from error
                        if final and directory is True:
                            raise NonDirectoryStorageTargetError() from error
                    except FileNotFoundError:
                        pass
                raise _bounded_open_error(error) from error
            os.close(current)
            current = following
        metadata = os.fstat(current)
        if directory is True and not stat_module.S_ISDIR(metadata.st_mode):
            raise NonDirectoryStorageTargetError()
        if directory is False and not stat_module.S_ISREG(metadata.st_mode):
            raise StorageResolutionError("Storage target is not a regular file")
        return current
    except Exception:
        os.close(current)
        raise


class _DescriptorCapability:
    __slots__ = ("_descriptor",)

    def __init__(self, descriptor: int) -> None:
        self._descriptor: int | None = descriptor

    def __enter__(self) -> Self:
        self._require_descriptor()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def _require_descriptor(self) -> int:
        if self._descriptor is None:
            raise StorageResolutionError("Storage capability is closed")
        return self._descriptor

    def fileno(self) -> int:
        return self._require_descriptor()

    def subprocess_fd(self, *argv: str) -> tuple[tuple[str, ...], tuple[int, ...]]:
        descriptor = self._require_descriptor()
        return (*argv, f"/proc/self/fd/{descriptor}"), (descriptor,)

    def close(self) -> None:
        if self._descriptor is not None:
            os.close(self._descriptor)
            self._descriptor = None


class ReadCapability(_DescriptorCapability):
    @contextmanager
    def binary_file(self) -> Iterator[BinaryIO]:
        descriptor = os.dup(self._require_descriptor())
        with os.fdopen(descriptor, "rb", closefd=True) as file:
            yield file

    def read(self) -> bytes:
        descriptor = self._require_descriptor()
        os.lseek(descriptor, 0, os.SEEK_SET)
        chunks = []
        while chunk := os.read(descriptor, 1024 * 1024):
            chunks.append(chunk)
        return b"".join(chunks)
