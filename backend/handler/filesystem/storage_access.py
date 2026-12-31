from __future__ import annotations

import hashlib
import os
import stat as stat_module
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import BinaryIO

from exceptions.storage_exceptions import (
    DescriptorHashBudgetError,
    DescriptorHashConcurrentChangeError,
    DescriptorHashDeadlineError,
    DescriptorHashShortReadError,
    StorageResolutionError,
)
from handler.filesystem.owned_publication import (
    IndeterminateOwnedPublicationError as IndeterminateOwnedPublicationError,
)
from handler.filesystem.owned_publication import PreparedOwnedFile as PreparedOwnedFile
from handler.filesystem.storage_access_core import (
    ReadCapability,
)
from handler.filesystem.storage_access_core import (
    _bounded_open_error as _bounded_open_error,
)
from handler.filesystem.storage_access_core import (
    _DescriptorCapability,
)
from handler.filesystem.storage_access_core import _open_root as _open_root
from handler.filesystem.storage_access_core import (
    _open_target,
)
from handler.filesystem.storage_owned_access import OwnedCreate as OwnedCreate
from handler.filesystem.storage_owned_access import OwnedDelete as OwnedDelete
from handler.filesystem.storage_owned_access import OwnedDirectory as OwnedDirectory
from handler.filesystem.storage_owned_access import OwnedRead as OwnedRead
from handler.filesystem.storage_owned_access import OwnedReplace as OwnedReplace
from handler.filesystem.storage_owned_access import (
    open_owned_access as open_owned_access,
)
from handler.filesystem.storage_policy import (
    ExternalStorageDescriptor,
    OwnedStorageDescriptor,
    StorageOperation,
    StoragePolicy,
)
from handler.filesystem.storage_resolver import normalize_relative_path

_DIRECTORY_OPERATIONS = {
    StorageOperation.RESOLVE,
    StorageOperation.LIST,
    StorageOperation.SCAN,
}


class ResolveCapability(_DescriptorCapability):
    def resolve(self) -> os.stat_result:
        return os.fstat(self._require_descriptor())


class ListCapability(_DescriptorCapability):
    def list(self) -> tuple[str, ...]:
        return tuple(sorted(os.listdir(self._require_descriptor())))


class StatCapability(_DescriptorCapability):
    def stat(self) -> os.stat_result:
        return os.fstat(self._require_descriptor())


@dataclass(frozen=True, slots=True)
class ScannedEntry:
    name: str
    metadata: os.stat_result


@dataclass(frozen=True, slots=True)
class BoundedScan:
    entries: tuple[ScannedEntry, ...]
    complete: bool
    reason: str = ""


@dataclass(frozen=True, slots=True)
class ScanPage:
    entries: tuple[ScannedEntry, ...]
    next_cookie: int | None
    signature: tuple[int, ...]
    reason: str = ""


def directory_signature(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


class ScanCapability(_DescriptorCapability):
    def scan(self) -> tuple[str, ...]:
        return tuple(sorted(os.listdir(self._require_descriptor())))

    def scan_page(
        self,
        cookie: int = 0,
        *,
        signature: tuple[int, ...] | None = None,
        max_entries: int = 256,
    ) -> ScanPage:
        """Read one advisory page; a changed directory invalidates its cursor.

        The signature fences directory mutations, not changes to descendants.
        Callers must revalidate every relevant subtree before granting reuse.
        """
        from handler.filesystem.directory_cookie import directory_entry

        if type(cookie) is not int or cookie < 0 or cookie >= 2**63:
            raise ValueError("invalid_directory_cookie")
        if type(max_entries) is not int or not 1 <= max_entries <= 256:
            raise ValueError("invalid_directory_page_size")
        if cookie and signature is None:
            raise ValueError("directory_signature_required")
        descriptor = self._require_descriptor()
        entries: list[ScannedEntry] = []
        try:
            before = directory_signature(os.fstat(descriptor))
            if signature is not None and signature != before:
                return ScanPage((), None, before, "unstable_directory")
            next_cookie: int | None = cookie
            for _ in range(max_entries):
                assert next_cookie is not None
                item = directory_entry(descriptor, next_cookie)
                if item is None:
                    next_cookie = None
                    break
                next_cookie, name = item
                if name in {".", ".."}:
                    continue
                metadata = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
                if not (
                    stat_module.S_ISDIR(metadata.st_mode)
                    or stat_module.S_ISREG(metadata.st_mode)
                ):
                    return ScanPage((), None, before, "unsupported_entry")
                entries.append(ScannedEntry(name, metadata))
            if before != directory_signature(os.fstat(descriptor)):
                return ScanPage((), None, before, "unstable_directory")
            return ScanPage(tuple(entries), next_cookie, before)
        except OSError:
            return ScanPage((), None, (), "unreadable")

    def scan_bounded(self, max_entries: int, *, check=lambda: None) -> BoundedScan:
        """Bound retained entries before allocation; never open entry bodies."""
        if type(max_entries) is not int or max_entries < 0:
            raise ValueError("max_entries must be a nonnegative integer")
        descriptor = self._require_descriptor()
        entries: list[ScannedEntry] = []
        try:
            before = directory_signature(os.fstat(descriptor))
            check()
            with os.scandir(descriptor) as iterator:
                for entry in iterator:
                    check()
                    if len(entries) == max_entries:
                        return BoundedScan(tuple(entries), False, "entry_limit")
                    metadata = os.stat(
                        entry.name, dir_fd=descriptor, follow_symlinks=False
                    )
                    if not (
                        stat_module.S_ISDIR(metadata.st_mode)
                        or stat_module.S_ISREG(metadata.st_mode)
                    ):
                        return BoundedScan(tuple(entries), False, "unsupported_entry")
                    entries.append(ScannedEntry(entry.name, metadata))
            check()
            if before != directory_signature(os.fstat(descriptor)):
                return BoundedScan(tuple(entries), False, "unstable_directory")
        except OSError:
            return BoundedScan(tuple(entries), False, "unreadable")
        return BoundedScan(tuple(sorted(entries, key=lambda entry: entry.name)), True)


class HashCapability(_DescriptorCapability):
    def hash(self, algorithm: str = "sha256") -> str:
        try:
            digest = hashlib.new(algorithm)
        except ValueError as error:
            raise StorageResolutionError("Unsupported hash algorithm") from error
        descriptor = self._require_descriptor()
        os.lseek(descriptor, 0, os.SEEK_SET)
        while chunk := os.read(descriptor, 1024 * 1024):
            digest.update(chunk)
        return digest.hexdigest()


class StreamCapability(_DescriptorCapability):
    def stream(self, chunk_size: int = 1024 * 1024) -> Iterator[bytes]:
        descriptor = self._require_descriptor()
        os.lseek(descriptor, 0, os.SEEK_SET)
        while chunk := os.read(descriptor, chunk_size):
            yield chunk


class DownloadCapability(_DescriptorCapability):
    @contextmanager
    def binary_file(self) -> Iterator[BinaryIO]:
        descriptor = os.dup(self._require_descriptor())
        with os.fdopen(descriptor, "rb", closefd=True) as file:
            yield file

    def download(self, chunk_size: int = 1024 * 1024) -> Iterator[bytes]:
        descriptor = self._require_descriptor()
        os.lseek(descriptor, 0, os.SEEK_SET)
        while chunk := os.read(descriptor, chunk_size):
            yield chunk


_CAPABILITIES = {
    StorageOperation.RESOLVE: ResolveCapability,
    StorageOperation.LIST: ListCapability,
    StorageOperation.STAT: StatCapability,
    StorageOperation.READ: ReadCapability,
    StorageOperation.SCAN: ScanCapability,
    StorageOperation.HASH: HashCapability,
    StorageOperation.STREAM: StreamCapability,
    StorageOperation.DOWNLOAD: DownloadCapability,
}


def open_storage_access(
    storage_root: ExternalStorageDescriptor | OwnedStorageDescriptor,
    operation: StorageOperation,
    raw_relative_path: str,
) -> _DescriptorCapability:
    """Authorize and bind one external read operation to an already-open descriptor."""
    if not isinstance(storage_root, ExternalStorageDescriptor):
        raise TypeError("a bound external storage descriptor is required")
    grant = StoragePolicy.authorize(operation, storage_root)
    relative_path = normalize_relative_path(
        raw_relative_path, allow_root=grant.operation in _DIRECTORY_OPERATIONS
    )
    capability_type = _CAPABILITIES[grant.operation]
    target = _open_target(
        storage_root,
        relative_path,
        directory=(
            True
            if grant.operation in _DIRECTORY_OPERATIONS
            else None if grant.operation is StorageOperation.STAT else False
        ),
    )
    return capability_type(target)


@dataclass(frozen=True, slots=True)
class DescriptorFileMetadata:
    device: int
    inode: int
    mode: int
    size: int
    mtime_ns: int
    ctime_ns: int


@dataclass(frozen=True, slots=True)
class DescriptorHashResult:
    sha256: str
    bytes_read: int
    before: DescriptorFileMetadata
    after: DescriptorFileMetadata


def _descriptor_metadata(metadata: os.stat_result) -> DescriptorFileMetadata:
    return DescriptorFileMetadata(
        device=metadata.st_dev,
        inode=metadata.st_ino,
        mode=metadata.st_mode,
        size=metadata.st_size,
        mtime_ns=metadata.st_mtime_ns,
        ctime_ns=metadata.st_ctime_ns,
    )


def hash_descriptor_file(
    descriptor: ExternalStorageDescriptor,
    relative_path: str,
    *,
    max_bytes: int,
    deadline_monotonic: float,
    monotonic=time.monotonic,
) -> DescriptorHashResult:
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    if not isinstance(deadline_monotonic, (int, float)):
        raise TypeError("deadline_monotonic must be numeric")

    with open_storage_access(
        descriptor, StorageOperation.HASH, relative_path
    ) as capability:
        file_descriptor = capability.fileno()
        before = _descriptor_metadata(os.fstat(file_descriptor))
        if not stat_module.S_ISREG(before.mode):
            raise DescriptorHashConcurrentChangeError()
        if before.size > max_bytes:
            raise DescriptorHashBudgetError()

        digest = hashlib.sha256()
        bytes_read = 0
        os.lseek(file_descriptor, 0, os.SEEK_SET)
        while bytes_read < before.size:
            if monotonic() >= deadline_monotonic:
                raise DescriptorHashDeadlineError()
            requested = min(1024 * 1024, before.size - bytes_read)
            try:
                chunk = os.read(file_descriptor, requested)
            except OSError as error:
                raise StorageResolutionError(
                    "Storage hash read could not be completed"
                ) from error
            if monotonic() >= deadline_monotonic:
                raise DescriptorHashDeadlineError()
            if not chunk:
                raise DescriptorHashShortReadError()
            if len(chunk) > requested:
                raise DescriptorHashConcurrentChangeError()
            digest.update(chunk)
            bytes_read += len(chunk)

        if monotonic() >= deadline_monotonic:
            raise DescriptorHashDeadlineError()
        try:
            extra = os.read(file_descriptor, 1)
        except OSError as error:
            raise StorageResolutionError(
                "Storage hash read could not be completed"
            ) from error
        if monotonic() >= deadline_monotonic:
            raise DescriptorHashDeadlineError()
        if extra:
            raise DescriptorHashConcurrentChangeError()
        after = _descriptor_metadata(os.fstat(file_descriptor))
        if before != after or not stat_module.S_ISREG(after.mode):
            raise DescriptorHashConcurrentChangeError()
        return DescriptorHashResult(digest.hexdigest(), bytes_read, before, after)
