import bz2
import os
import tarfile
import zipfile
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import IO, Any, Literal

from handler.filesystem.storage_access import ReadCapability

FILE_READ_CHUNK_SIZE = 1024 * 8


def archive_subprocess_input(
    capability: ReadCapability, *argv: str
) -> tuple[tuple[str, ...], tuple[int, ...]]:
    if not isinstance(capability, ReadCapability):
        raise TypeError("a read capability is required")
    return capability.subprocess_fd(*argv)


def read_basic_file(file_path: os.PathLike[str]) -> Iterator[bytes]:
    with open(file_path, "rb") as file:
        while chunk := file.read(FILE_READ_CHUNK_SIZE):
            yield chunk


def read_zip_file(file: ReadCapability | IO[bytes]) -> Iterator[bytes]:
    try:
        if not isinstance(file, ReadCapability):
            raise TypeError("a read capability or binary handle is required")
        with file.binary_file() as source, zipfile.ZipFile(source, "r") as archive:
            largest_file = max(archive.infolist(), key=lambda entry: entry.file_size)
            with archive.open(largest_file, "r") as member:
                yield from _iter_chunks(member)
    except (zipfile.BadZipFile, RuntimeError, OSError):
        if isinstance(file, Path):
            yield from read_basic_file(file)


def read_tar_file(
    file_path: Path, mode: Literal["r", "r:*", "r:", "r:gz", "r:bz2", "r:xz"] = "r"
) -> Iterator[bytes]:
    try:
        with tarfile.open(file_path, mode) as archive:
            regular_files = [
                member for member in archive.getmembers() if member.isfile()
            ]
            largest_file = max(regular_files, key=lambda member: member.size)
            member = archive.extractfile(largest_file)
            assert member is not None
            with member:
                with member:
                    yield from _iter_chunks(member)
    except tarfile.ReadError:
        yield from read_basic_file(file_path)


def read_gz_file(file_path: Path) -> Iterator[bytes]:
    return read_tar_file(file_path, "r:gz")


def read_bz2_file(file_path: Path) -> Iterator[bytes]:
    try:
        with bz2.BZ2File(file_path, "rb") as file:
            yield from _iter_chunks(file)
    except EOFError:
        yield from read_basic_file(file_path)


def _iter_chunks(reader: IO[bytes]) -> Iterator[bytes]:
    while chunk := reader.read(FILE_READ_CHUNK_SIZE):
        yield chunk


def process_largest_7z_member(
    file_path: Path,
    fn_hash_update: Callable[[bytes | bytearray], None],
    *,
    subprocess_module: Any,
    log: Any,
    timeout: float,
    stream_extractor_until_idle: Callable[..., Iterator[bytes]],
    seven_zip_path: str,
) -> bool:
    """Stream a 7z archive's largest member through the supplied hash callback."""
    try:
        result = subprocess_module.run(
            [seven_zip_path, "l", "-slt", "-ba", str(file_path)],
            capture_output=True,
            text=True,
            check=True,
            timeout=timeout,
            shell=False,
        )
        largest_file = None
        largest_size = 0
        current_file = None
        current_size = 0

        for line in result.stdout.split("\n"):
            line = line.lstrip()
            if line.startswith("Path = "):
                current_file = line.split(" = ", 1)[1]
            elif line.startswith("Size = "):
                try:
                    current_size = int(line.split(" = ")[1].strip())
                except ValueError:
                    current_size = 0
            elif line.startswith("Attributes = "):
                attributes = line.split(" = ")[1].strip()
                if current_file and not attributes.startswith("D"):
                    if current_size > largest_size:
                        largest_size = current_size
                        largest_file = current_file

        if not largest_file:
            return False

        log.debug(f"Extracting {largest_file} from {file_path}...")
        timed_out = False

        def mark_timed_out() -> None:
            nonlocal timed_out
            timed_out = True

        with subprocess_module.Popen(
            [seven_zip_path, "e", str(file_path), largest_file, "-so", "-y", "-spd"],
            stdout=subprocess_module.PIPE,
            stderr=subprocess_module.DEVNULL,
            shell=False,
        ) as process:
            if process.stdout:
                for chunk in stream_extractor_until_idle(
                    process,
                    timeout,
                    mark_timed_out,
                    chunk_size=FILE_READ_CHUNK_SIZE,
                ):
                    fn_hash_update(chunk)

        if timed_out:
            log.error("7z extraction stalled without output")
            return False
        if process.returncode != 0:
            log.error(f"7z extraction failed with return code {process.returncode}")
            return False
        return True
    except (
        subprocess_module.TimeoutExpired,
        subprocess_module.CalledProcessError,
        FileNotFoundError,
    ) as error:
        log.error(f"Error processing 7z file: {error}")
        return False
