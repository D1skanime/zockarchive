import fnmatch
import re
import tempfile
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Final

from utils.archive_readers import FILE_READ_CHUNK_SIZE
from utils.filesystem import COMPRESSED_FILE_EXTENSIONS

SEVEN_ZIP_PATH = "/usr/bin/7zz"
BSDTAR_PATH = "/usr/bin/bsdtar"
RAR_FILE_EXTENSIONS: Final = (".rar",)
_MTREE_OCTAL_ESCAPE: Final = re.compile(rb"\\([0-7]{3})")
_BSDTAR_GLOB_METACHARACTERS: Final = frozenset("\\*?[]")


class ArchiveReadError(Exception):
    """An archive's members could not be fully read."""


@dataclass(frozen=True)
class ArchiveCommandDependencies:
    """Runtime bindings supplied by the legacy archive facade.

    Command helpers deliberately do not import these dependencies so patches on
    `utils.archives` continue to control every listing and extraction.
    """

    subprocess: Any
    log: Any
    timeout: float
    stream_extractor_until_idle: Callable[..., Iterator[bytes]]
    error_type: type[ArchiveReadError]


def read_zip_archive_files(
    file_path: Path,
    excluded_names: list[str],
    excluded_exts: list[str],
) -> Iterator[tuple[str, int, Iterator[bytes]]]:
    import zipfile

    try:
        with zipfile.ZipFile(file_path, "r") as archive:
            entries = sorted(archive.infolist(), key=lambda entry: entry.filename)
            for entry in entries:
                if entry.is_dir() or is_member_excluded(
                    entry.filename, excluded_names, excluded_exts
                ):
                    continue
                with archive.open(entry, "r") as member:
                    yield entry.filename, entry.file_size, iter_chunks(member)
    except (zipfile.BadZipFile, RuntimeError, OSError):
        return


def read_tar_archive_files(
    file_path: Path,
    excluded_names: list[str],
    excluded_exts: list[str],
) -> Iterator[tuple[str, int, Iterator[bytes]]]:
    import tarfile

    try:
        with tarfile.open(file_path, "r:*") as archive:
            members = sorted(
                (member for member in archive.getmembers() if member.isfile()),
                key=lambda member: member.name,
            )
            for member in members:
                if is_member_excluded(member.name, excluded_names, excluded_exts):
                    continue
                extracted = archive.extractfile(member)
                if extracted is None:
                    continue
                with extracted:
                    yield member.name, member.size, iter_chunks(extracted)
    except tarfile.ReadError:
        return


def iter_chunks(reader: Any) -> Iterator[bytes]:
    while chunk := reader.read(FILE_READ_CHUNK_SIZE):
        yield chunk


def is_member_excluded(
    member: str, excluded_names: list[str], excluded_exts: list[str]
) -> bool:
    base_name = Path(member).name
    lower = base_name.lower()
    if any(lower.endswith("." + extension) for extension in excluded_exts):
        return True
    return any(
        base_name == excluded or fnmatch.fnmatch(base_name, excluded)
        for excluded in excluded_names
    )


def read_7z_archive_files(
    file_path: Path,
    excluded_names: list[str],
    excluded_exts: list[str],
    *,
    dependencies: ArchiveCommandDependencies,
) -> Iterator[tuple[str, int, Iterator[bytes]]]:
    entries = [
        (name, size)
        for name, size in list_archive_file_members(
            file_path, dependencies=dependencies
        )
        if not is_member_excluded(name, excluded_names, excluded_exts)
    ]
    yield from stream_archive_members(file_path, entries, dependencies=dependencies)


def read_rar_archive_files(
    file_path: Path,
    excluded_names: list[str],
    excluded_exts: list[str],
    *,
    dependencies: ArchiveCommandDependencies,
) -> Iterator[tuple[str, int, Iterator[bytes]]]:
    entries = [
        (name, size)
        for name, size in list_rar_file_members(file_path, dependencies=dependencies)
        if not is_member_excluded(name, excluded_names, excluded_exts)
    ]
    yield from stream_archive_members(file_path, entries, dependencies=dependencies)


def stream_archive_members(
    file_path: Path,
    entries: list[tuple[str, int]],
    *,
    dependencies: ArchiveCommandDependencies,
) -> Iterator[tuple[str, int, Iterator[bytes]]]:
    """Stream sorted members with the facade's no-output timeout semantics."""
    timed_out = False

    def mark_timed_out() -> None:
        nonlocal timed_out
        timed_out = True

    for name, size in sorted(entries, key=lambda entry: entry[0]):
        if timed_out:
            break
        try:
            with dependencies.subprocess.Popen(
                archive_member_command(file_path, name),
                stdout=dependencies.subprocess.PIPE,
                stderr=dependencies.subprocess.DEVNULL,
                shell=False,
            ) as process:
                if process.stdout is None:
                    continue
                yield name, size, dependencies.stream_extractor_until_idle(
                    process,
                    dependencies.timeout,
                    mark_timed_out,
                    chunk_size=FILE_READ_CHUNK_SIZE,
                )
            if not timed_out and process.returncode != 0:
                raise dependencies.error_type(
                    f"Extraction of {name} from {file_path} failed "
                    f"with code {process.returncode}"
                )
        except (OSError, ValueError) as error:
            raise dependencies.error_type(
                f"Error extracting {name} from {file_path}: {error}"
            ) from error

    if timed_out:
        raise dependencies.error_type(
            f"Extraction timed out reading members of {file_path}"
        )


def is_rar_archive(file_path: Path) -> bool:
    return str(file_path).lower().endswith(RAR_FILE_EXTENSIONS)


def bsdtar_member_pattern(member: str) -> str:
    """Escape a member name so bsdtar matches it literally."""
    return "".join(
        f"\\{character}" if character in _BSDTAR_GLOB_METACHARACTERS else character
        for character in member
    )


def unescape_mtree_path(raw: bytes) -> str:
    unescaped = _MTREE_OCTAL_ESCAPE.sub(
        lambda match: bytes([int(match.group(1), 8)]), raw
    )
    return unescaped.decode("utf-8", errors="surrogateescape")


def list_rar_file_members(
    file_path: Path, *, dependencies: ArchiveCommandDependencies
) -> list[tuple[str, int]]:
    try:
        result = dependencies.subprocess.run(
            [
                BSDTAR_PATH,
                "-cf",
                "-",
                "--format=mtree",
                "--options=!all,type,size",
                f"@{file_path}",
            ],
            capture_output=True,
            check=True,
            timeout=dependencies.timeout,
            shell=False,
        )
    except (
        dependencies.subprocess.TimeoutExpired,
        dependencies.subprocess.CalledProcessError,
        FileNotFoundError,
    ) as error:
        dependencies.log.error(f"Error listing RAR archive {file_path}: {error}")
        raise dependencies.error_type("RAR member listing incomplete") from error

    entries: list[tuple[str, int]] = []
    for line in result.stdout.splitlines():
        if not line or line.startswith((b"#", b"/")):
            continue
        raw_path, _, keywords = line.partition(b" ")
        fields = dict(
            field.split(b"=", 1) for field in keywords.split() if b"=" in field
        )
        if fields.get(b"type") != b"file":
            continue
        try:
            size = int(fields.get(b"size", b"0"))
        except ValueError:
            size = 0
        name = unescape_mtree_path(raw_path).removeprefix("./")
        if name:
            entries.append((name, size))
    return entries


def archive_member_command(file_path: Path, member: str) -> list[str]:
    """Build the command which streams a single archive member to stdout."""
    if is_rar_archive(file_path):
        return [
            BSDTAR_PATH,
            "-xOf",
            str(file_path),
            "--",
            bsdtar_member_pattern(member),
        ]
    return [SEVEN_ZIP_PATH, "e", str(file_path), member, "-so", "-y", "-spd"]


def list_archive_file_members(
    file_path: Path, *, dependencies: ArchiveCommandDependencies
) -> list[tuple[str, int]]:
    if is_rar_archive(file_path):
        return list_rar_file_members(file_path, dependencies=dependencies)
    try:
        result = dependencies.subprocess.run(
            [SEVEN_ZIP_PATH, "l", "-slt", "-ba", str(file_path)],
            capture_output=True,
            text=True,
            check=True,
            timeout=dependencies.timeout,
            shell=False,
        )
    except (
        dependencies.subprocess.TimeoutExpired,
        dependencies.subprocess.CalledProcessError,
        FileNotFoundError,
    ) as error:
        dependencies.log.error(f"Error listing archive {file_path}: {error}")
        raise dependencies.error_type("Archive member listing incomplete") from error

    entries: list[tuple[str, int]] = []
    current_file: str | None = None
    current_size = 0
    current_is_dir = False

    def commit() -> None:
        if current_file and not current_is_dir:
            entries.append((current_file, current_size))

    for line in result.stdout.split("\n"):
        line = line.lstrip()
        if line.startswith("Path = "):
            commit()
            current_file = line.split(" = ", 1)[1]
            current_size = 0
            current_is_dir = False
        elif line.startswith("Size = "):
            try:
                current_size = int(line.split(" = ")[1].strip())
            except ValueError:
                current_size = 0
        elif line.startswith("Attributes = "):
            current_is_dir = line.split(" = ")[1].strip().startswith("D")
    commit()
    return entries


def extract_member_to_dir(
    file_path: Path,
    member: str,
    dest_dir: Path,
    deadline: float,
    *,
    dependencies: ArchiveCommandDependencies,
) -> Path | None:
    dest_path = dest_dir / Path(member).name
    try:
        with tempfile.TemporaryFile() as stderr_file:
            with (
                open(dest_path, "wb") as dest_file,
                dependencies.subprocess.Popen(
                    archive_member_command(file_path, member),
                    stdout=dependencies.subprocess.PIPE,
                    stderr=stderr_file,
                    shell=False,
                ) as process,
            ):
                assert process.stdout is not None
                while chunk := process.stdout.read(FILE_READ_CHUNK_SIZE):
                    if time.monotonic() > deadline:
                        process.terminate()
                        dependencies.log.error(
                            f"Extraction of {member} from {file_path} timed out"
                        )
                        dest_path.unlink(missing_ok=True)
                        return None
                    dest_file.write(chunk)
            if process.returncode != 0:
                stderr_file.seek(0)
                detail = stderr_file.read().decode(errors="replace").strip()
                dependencies.log.error(
                    f"Extraction of {member} from {file_path} failed "
                    f"with code {process.returncode}: {detail or 'no error output'}"
                )
                dest_path.unlink(missing_ok=True)
                return None
        return dest_path
    except OSError as error:
        dependencies.log.error(f"Error extracting {member} from {file_path}: {error}")
        dest_path.unlink(missing_ok=True)
        return None


def extract_largest_archive_member(
    file_path: Path, dest_dir: Path, *, dependencies: ArchiveCommandDependencies
) -> Path | None:
    """Extract one largest member, unwrapping one nested compressed layer."""
    deadline = time.monotonic() + dependencies.timeout
    source = file_path
    for _ in range(2):
        members = list_archive_file_members(source, dependencies=dependencies)
        extracted = (
            extract_member_to_dir(
                source,
                max(members, key=lambda member: member[1])[0],
                dest_dir,
                deadline,
                dependencies=dependencies,
            )
            if members
            else None
        )
        if source != file_path:
            source.unlink(missing_ok=True)
        if extracted is None:
            return None
        if not str(extracted).lower().endswith(tuple(COMPRESSED_FILE_EXTENSIONS)):
            return extracted
        source = extracted
    dependencies.log.error(f"Archive {file_path} is nested too deeply to extract")
    source.unlink(missing_ok=True)
    return None
