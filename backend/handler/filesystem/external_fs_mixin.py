"""Read-only access adapter for external storage."""

import asyncio
import stat
from pathlib import Path
from typing import BinaryIO

from starlette.datastructures import UploadFile

from exceptions.storage_exceptions import StorageResolutionError

from .storage_policy import ExternalStorageDescriptor, StorageOperation, StoragePolicy


class ExternalFSMixin:
    """Legacy read adapter that cannot acquire mutation authority."""

    def __init__(
        self,
        base_path: str | Path,
        storage: ExternalStorageDescriptor,
    ) -> None:
        if not isinstance(storage, ExternalStorageDescriptor):
            raise TypeError("external handler requires an external storage descriptor")
        if Path(base_path).resolve() != Path(storage._root_path).resolve():
            raise ValueError("external storage descriptor does not match base path")
        self.storage = storage
        self.base_path = Path(base_path).resolve()
        self._locks: dict[str, asyncio.Lock] = {}
        self._lock_mutex = asyncio.Lock()

    def _deny_mutation(self, operation: StorageOperation) -> None:
        StoragePolicy.authorize(operation, self.storage)

    def open_access(self, operation: StorageOperation, relative_path: str):
        from .storage_access import open_storage_access

        return open_storage_access(self.storage, operation, relative_path)

    async def list_directories(self, path: str) -> list[str]:
        with self.open_access(StorageOperation.LIST, path) as listing:
            entries = listing.list()
        directories = []
        for entry in entries:
            relative = f"{path}/{entry}" if path else entry
            try:
                with self.open_access(StorageOperation.STAT, relative) as metadata:
                    if stat.S_ISDIR(metadata.stat().st_mode):
                        directories.append(entry)
            except StorageResolutionError:
                continue
        return directories

    async def list_files(self, path: str) -> list[str]:
        with self.open_access(StorageOperation.LIST, path) as listing:
            entries = listing.list()
        files = []
        for entry in entries:
            relative = f"{path}/{entry}" if path else entry
            try:
                with self.open_access(StorageOperation.STAT, relative) as metadata:
                    if stat.S_ISREG(metadata.stat().st_mode):
                        files.append(entry)
            except StorageResolutionError:
                continue
        return files

    async def read_file(self, file_path: str) -> bytes:
        with self.open_access(StorageOperation.READ, file_path) as reader:
            return reader.read()

    async def file_exists(self, file_path: str) -> bool:
        try:
            with self.open_access(StorageOperation.STAT, file_path) as metadata:
                metadata.stat()
            return True
        except StorageResolutionError:
            return False

    async def get_file_size(self, file_path: str) -> int:
        with self.open_access(StorageOperation.STAT, file_path) as metadata:
            return metadata.stat().st_size

    async def make_directory(self, path: str) -> None:
        self._deny_mutation(StorageOperation.MKDIR)

    async def remove_directory(self, path: str) -> None:
        self._deny_mutation(StorageOperation.DELETE)

    async def write_file(
        self,
        file: UploadFile | BinaryIO | bytes,
        path: str,
        filename: str | None = None,
        overwrite: bool = False,
    ) -> None:
        self._deny_mutation(
            StorageOperation.OVERWRITE if overwrite else StorageOperation.WRITE
        )

    async def write_file_streamed(self, path: str, filename: str):
        self._deny_mutation(StorageOperation.WRITE)

    async def copy_file(
        self,
        source_file: str | Path,
        dest_file: str,
        overwrite: bool = False,
        *,
        allow_link: bool = False,
    ) -> None:
        self._deny_mutation(StorageOperation.COPY)

    async def move_file_or_folder(self, source_path: str, dest_path: str) -> None:
        self._deny_mutation(StorageOperation.MOVE)

    async def remove_file(self, file_path: str) -> None:
        self._deny_mutation(StorageOperation.DELETE)
