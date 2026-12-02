"""Deterministic ZIP64 intervals over already-authorized manifest evidence.

This module deliberately knows neither source paths nor storage capabilities.
Callers provide immutable manifest facts and a mapping-bound callback for the
small source interval that intersects a requested archive interval.
"""

from __future__ import annotations

import hashlib
import struct
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

ARCHIVE_FORMAT_REVISION = "za-zip64-stored-v1"
_ZIP_STORED = 0
_UTF8_FLAG = 0x800
_ZIP64_SENTINEL = 0xFFFFFFFF
_ZIP64_COUNT_SENTINEL = 0xFFFF
_VERSION_NEEDED = 45
_VERSION_MADE_BY = (3 << 8) | _VERSION_NEEDED
_DOS_TIME = 0
_DOS_DATE = 0x21
_ZIP64_EXTRA_ID = 0x0001


@dataclass(frozen=True)
class DeterministicZipEntry:
    """One ordered, persisted ZIP entry fact without a source path."""

    ordinal: int
    destination: str
    size_bytes: int
    crc32: int

    def __post_init__(self) -> None:
        if self.ordinal < 0 or self.size_bytes < 0:
            raise ValueError("ZIP entry ordinal and size must be non-negative")
        if not 0 <= self.crc32 <= _ZIP64_SENTINEL:
            raise ValueError("ZIP entry CRC32 must be an unsigned 32-bit integer")
        if not self.destination or "\\x00" in self.destination:
            raise ValueError("ZIP entry destination must be a non-empty UTF-8 name")

    @property
    def name_bytes(self) -> bytes:
        name = self.destination.encode("utf-8")
        if len(name) > _ZIP64_COUNT_SENTINEL:
            raise ValueError("ZIP entry destination exceeds ZIP name limits")
        return name


@dataclass(frozen=True)
class DeterministicZipEntryLayout:
    """Calculated offsets for one stored entry in the logical ZIP stream."""

    entry: DeterministicZipEntry
    local_header_offset: int
    data_offset: int
    central_directory_offset: int
    local_record: bytes
    central_record: bytes

    @property
    def data_length(self) -> int:
        return self.entry.size_bytes

    @property
    def end_offset(self) -> int:
        return self.data_offset + self.data_length


@dataclass(frozen=True)
class DeterministicZipLayout:
    """A finite, versioned ZIP64 layout derived only from persisted facts."""

    revision: str
    entries: tuple[DeterministicZipEntryLayout, ...]
    central_directory_offset: int
    central_directory_length: int
    tail: bytes
    content_length: int

    @classmethod
    def from_entries(
        cls,
        revision: str,
        entries: Sequence[DeterministicZipEntry],
    ) -> DeterministicZipLayout:
        """Calculate the one supported stored ZIP64 representation."""
        if revision != ARCHIVE_FORMAT_REVISION:
            raise ValueError("Unsupported deterministic ZIP format revision")
        ordered = tuple(entries)
        if tuple(entry.ordinal for entry in ordered) != tuple(range(len(ordered))):
            raise ValueError("ZIP entry ordinals must be canonical and contiguous")

        offset = 0
        layouts: list[DeterministicZipEntryLayout] = []
        for entry in ordered:
            local = _local_record(entry)
            layout = DeterministicZipEntryLayout(
                entry=entry,
                local_header_offset=offset,
                data_offset=offset + len(local),
                central_directory_offset=0,
                local_record=local,
                central_record=b"",
            )
            layouts.append(layout)
            offset = layout.end_offset

        central_directory_offset = offset
        completed: list[DeterministicZipEntryLayout] = []
        for layout in layouts:
            central = _central_record(layout.entry, layout.local_header_offset)
            completed_layout = DeterministicZipEntryLayout(
                entry=layout.entry,
                local_header_offset=layout.local_header_offset,
                data_offset=layout.data_offset,
                central_directory_offset=offset,
                local_record=layout.local_record,
                central_record=central,
            )
            completed.append(completed_layout)
            offset += len(central)

        central_directory_length = offset - central_directory_offset
        tail = _archive_tail(
            entry_count=len(completed),
            central_directory_offset=central_directory_offset,
            central_directory_length=central_directory_length,
        )
        return cls(
            revision=revision,
            entries=tuple(completed),
            central_directory_offset=central_directory_offset,
            central_directory_length=central_directory_length,
            tail=tail,
            content_length=offset + len(tail),
        )


SourceIntervalReader = Callable[[DeterministicZipEntry, int, int], Iterator[bytes]]
ArchiveIntervalSegment = bytes | tuple[DeterministicZipEntry, int, int]


def iter_archive_interval(
    layout: DeterministicZipLayout,
    start: int,
    end: int,
    read_source: SourceIntervalReader,
) -> Iterator[bytes]:
    """Yield inclusive archive bytes without generating or reading a prefix.

    ``read_source`` receives a member-relative start and exact length only for a
    requested source-data intersection. It is never called for fixed ZIP bytes.
    """
    for segment in iter_archive_interval_segments(layout, start, end):
        if isinstance(segment, bytes):
            yield segment
            continue
        entry, relative_start, length = segment
        yield from _bounded_source_chunks(
            read_source(entry, relative_start, length), length
        )


def iter_archive_interval_segments(
    layout: DeterministicZipLayout, start: int, end: int
) -> Iterator[ArchiveIntervalSegment]:
    """Plan fixed and source segments for one inclusive archive interval.

    Async HTTP adapters use these same persisted intersections to await a
    mapping-bound lease without buffering the interval or replaying a prefix.
    """
    if type(start) is not int or type(end) is not int:
        raise ValueError("Archive interval bounds must be integers")
    if start < 0 or end < start or end >= layout.content_length:
        raise ValueError("Archive interval is outside the deterministic layout")

    for entry_layout in layout.entries:
        yield from _fixed_intersection(
            entry_layout.local_record,
            entry_layout.local_header_offset,
            start,
            end,
        )
        data_start = max(start, entry_layout.data_offset)
        data_end = min(end, entry_layout.end_offset - 1)
        if data_start <= data_end:
            yield (
                entry_layout.entry,
                data_start - entry_layout.data_offset,
                data_end - data_start + 1,
            )

    for entry_layout in layout.entries:
        yield from _fixed_intersection(
            entry_layout.central_record,
            entry_layout.central_directory_offset,
            start,
            end,
        )

    tail_offset = layout.content_length - len(layout.tail)
    yield from _fixed_intersection(layout.tail, tail_offset, start, end)


def archive_etag(layout: DeterministicZipLayout, generation_binding: str = "") -> str:
    """Hash the persisted facts that define one deterministic archive stream."""
    digest = hashlib.sha256()
    digest.update(layout.revision.encode())
    digest.update(b"\0")
    digest.update(str(layout.content_length).encode())
    digest.update(b"\0")
    digest.update(generation_binding.encode("ascii"))
    for entry in layout.entries:
        digest.update(b"\0")
        digest.update(entry.entry.ordinal.to_bytes(8, "big"))
        digest.update(entry.entry.destination.encode("utf-8"))
        digest.update(b"\0")
        for value in (
            entry.entry.size_bytes,
            entry.entry.crc32,
            entry.local_header_offset,
            entry.data_offset,
            entry.central_directory_offset,
            len(entry.local_record),
            len(entry.central_record),
        ):
            digest.update(value.to_bytes(16, "big"))
    return digest.hexdigest()


def _bounded_source_chunks(
    chunks: Iterator[bytes], expected_length: int
) -> Iterator[bytes]:
    remaining = expected_length
    for chunk in chunks:
        if not isinstance(chunk, bytes) or len(chunk) > remaining:
            raise ValueError("Authorized source returned an invalid archive interval")
        if chunk:
            remaining -= len(chunk)
            yield chunk
    if remaining:
        raise ValueError("Authorized source ended before the requested interval")


def _fixed_intersection(
    record: bytes, record_offset: int, start: int, end: int
) -> Iterator[bytes]:
    intersection_start = max(start, record_offset)
    intersection_end = min(end, record_offset + len(record) - 1)
    if intersection_start <= intersection_end:
        yield record[
            intersection_start - record_offset : intersection_end - record_offset + 1
        ]


def _local_record(entry: DeterministicZipEntry) -> bytes:
    name = entry.name_bytes
    extra = _zip64_extra(entry.size_bytes, entry.size_bytes)
    return (
        struct.pack(
            "<IHHHHHIIIHH",
            0x04034B50,
            _VERSION_NEEDED,
            _UTF8_FLAG,
            _ZIP_STORED,
            _DOS_TIME,
            _DOS_DATE,
            entry.crc32,
            _ZIP64_SENTINEL,
            _ZIP64_SENTINEL,
            len(name),
            len(extra),
        )
        + name
        + extra
    )


def _central_record(entry: DeterministicZipEntry, local_offset: int) -> bytes:
    name = entry.name_bytes
    extra = _zip64_extra(entry.size_bytes, entry.size_bytes, local_offset)
    return (
        struct.pack(
            "<IHHHHHHIIIHHHHHII",
            0x02014B50,
            _VERSION_MADE_BY,
            _VERSION_NEEDED,
            _UTF8_FLAG,
            _ZIP_STORED,
            _DOS_TIME,
            _DOS_DATE,
            entry.crc32,
            _ZIP64_SENTINEL,
            _ZIP64_SENTINEL,
            len(name),
            len(extra),
            0,
            0,
            0,
            0,
            _ZIP64_SENTINEL,
        )
        + name
        + extra
    )


def _zip64_extra(*values: int) -> bytes:
    if any(value < 0 or value > 0xFFFFFFFFFFFFFFFF for value in values):
        raise ValueError("ZIP64 value is outside the unsigned 64-bit range")
    payload = struct.pack(f"<{len(values)}Q", *values)
    return struct.pack("<HH", _ZIP64_EXTRA_ID, len(payload)) + payload


def _archive_tail(
    *, entry_count: int, central_directory_offset: int, central_directory_length: int
) -> bytes:
    zip64_eocd_offset = central_directory_offset + central_directory_length
    zip64_eocd = struct.pack(
        "<IQHHIIQQQQ",
        0x06064B50,
        44,
        _VERSION_MADE_BY,
        _VERSION_NEEDED,
        0,
        0,
        entry_count,
        entry_count,
        central_directory_length,
        central_directory_offset,
    )
    locator = struct.pack("<IIQI", 0x07064B50, 0, zip64_eocd_offset, 1)
    eocd = struct.pack(
        "<IHHHHIIH",
        0x06054B50,
        0,
        0,
        _ZIP64_COUNT_SENTINEL,
        _ZIP64_COUNT_SENTINEL,
        _ZIP64_SENTINEL,
        _ZIP64_SENTINEL,
        0,
    )
    return zip64_eocd + locator + eocd
