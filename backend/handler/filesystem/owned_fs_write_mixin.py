"""Owned file reads and writes use the handler's validated paths."""

from __future__ import annotations

from io import BytesIO
from tempfile import SpooledTemporaryFile
from typing import Any, BinaryIO

from anyio import open_file
from starlette.datastructures import UploadFile


class OwnedFSWriteMixin:
    async def write_file(
        self: Any,
        file: UploadFile | BinaryIO | BytesIO | bytes | SpooledTemporaryFile,
        path: str,
        filename: str | None = None,
    ) -> None:
        """
        Securely write file to filesystem.

        Args:
            file: File-like object to write
            path: Relative path within base directory
            filename: Optional filename override

        Returns:
            Dictionary with operation result and file info
        """

        original_filename = filename or getattr(file, "filename", None)
        if not original_filename:
            raise ValueError("Filename cannot be empty")

        # Validate and sanitize inputs
        sanitized_filename = self._sanitize_filename(original_filename)
        target_directory = self.validate_path(path)

        final_file_path = target_directory / sanitized_filename

        # Async thread-safe file operations
        lock = await self._get_file_lock(str(final_file_path))
        async with lock:
            # Ensure target directory exists
            target_directory.mkdir(parents=True, exist_ok=True)

            # Write file atomically
            async with self._atomic_write(final_file_path) as temp_path:
                async with await open_file(temp_path, "wb") as temp_file:
                    if isinstance(file, UploadFile):
                        while chunk := file.file.read(8192):
                            await temp_file.write(chunk)
                    elif isinstance(file, BinaryIO) or isinstance(
                        file, SpooledTemporaryFile
                    ):
                        file.seek(0)
                        while chunk := file.read(8192):
                            await temp_file.write(chunk)
                    elif isinstance(file, BytesIO):
                        await temp_file.write(file.getvalue())
                    elif isinstance(file, bytes):
                        await temp_file.write(file)
                    else:
                        raise ValueError("Unsupported file type for writing")

    async def write_file_streamed(self: Any, path: str, filename: str):
        """
        Write file to filesystem using a streamed approach.

        Args:
            path: Relative path within base directory
            filename: Name of the file to write

        Returns:
            File object for writing

        Raises:
            ValueError: If path or filename is invalid
        """
        if not path or not filename:
            raise ValueError("Path and filename cannot be empty")

        # Validate and sanitize inputs
        sanitized_filename = self._sanitize_filename(filename)
        target_directory = self.validate_path(path)

        final_file_path = target_directory / sanitized_filename

        # Async thread-safe file operations
        lock = await self._get_file_lock(str(final_file_path))
        async with lock:
            # Ensure target directory exists
            target_directory.mkdir(parents=True, exist_ok=True)

            # Open file for writing
            return await open_file(final_file_path, "wb")

    async def read_file(self: Any, file_path: str) -> bytes:
        """
        Read file from filesystem.

        Args:
            file_path: Relative path to the file

        Returns:
            File content as bytes

        Raises:
            FileNotFoundError: If file does not exist
        """
        if not file_path:
            raise ValueError("File path cannot be empty")

        # Validate and normalize path
        full_path = self.validate_path(file_path)

        # Async thread-safe file read
        lock = await self._get_file_lock(str(full_path))
        async with lock:
            if not full_path.is_file():
                raise FileNotFoundError(f"File not found: {full_path}")

            async with await open_file(full_path, "rb") as f:
                return await f.read()

    async def stream_file(self: Any, file_path: str):
        """
        Stream file from filesystem.

        Args:
            file_path: Relative path to the file

        Returns:
            File content as a stream

        Raises:
            FileNotFoundError: If file does not exist
        """
        if not file_path:
            raise ValueError("File path cannot be empty")

        # Validate and normalize path
        full_path = self.validate_path(file_path)

        # Async thread-safe file stream
        lock = await self._get_file_lock(str(full_path))
        async with lock:
            if not full_path.is_file():
                raise FileNotFoundError(f"File not found: {full_path}")

            return await open_file(full_path, "rb")
