"""Trusted local PS3 Title-ID extraction and conflict handling."""

from __future__ import annotations

import struct
from dataclasses import dataclass

from .sony_serials import extract_ps3_serial

_SFO_MAGIC = b"\x00PSF"
_SFO_HEADER = struct.Struct("<4sIIII")
_SFO_INDEX = struct.Struct("<HHIII")
_MAX_SFO_BYTES = 64 * 1024


@dataclass(frozen=True)
class PS3TitleIdEvidence:
    """Independent local observations, never a catalog identity or merge key."""

    serial: str | None
    conflict: bool


def extract_title_id_from_sfo(payload: bytes) -> str | None:
    """Read a validated TITLE_ID from a bounded PARAM.SFO payload.

    PARAM.SFO is a little-endian PSF table. Invalid offsets, non-text values,
    and unrecognised values deliberately produce no identifier.
    """
    if len(payload) < _SFO_HEADER.size or len(payload) > _MAX_SFO_BYTES:
        return None
    magic, _version, key_start, data_start, entry_count = _SFO_HEADER.unpack_from(
        payload
    )
    if magic != _SFO_MAGIC or entry_count > 256:
        return None
    index_end = _SFO_HEADER.size + entry_count * _SFO_INDEX.size
    if (
        index_end > len(payload)
        or key_start > len(payload)
        or data_start > len(payload)
    ):
        return None
    for index in range(entry_count):
        offset = _SFO_HEADER.size + index * _SFO_INDEX.size
        key_offset, _format, value_length, value_max_length, value_offset = (
            _SFO_INDEX.unpack_from(payload, offset)
        )
        key_begin, value_begin = key_start + key_offset, data_start + value_offset
        value_end = value_begin + value_length
        if (
            key_begin >= len(payload)
            or value_begin > len(payload)
            or value_end > len(payload)
            or value_length > value_max_length
        ):
            return None
        key_end = payload.find(b"\0", key_begin, len(payload))
        if key_end < 0 or payload[key_begin:key_end] != b"TITLE_ID":
            continue
        try:
            return extract_ps3_serial(
                payload[value_begin:value_end].decode("ascii").strip("\0 ")
            )
        except UnicodeDecodeError:
            return None
    return None


def resolve_ps3_title_id(
    sfo_payload: bytes | None, directory_or_filename: str
) -> PS3TitleIdEvidence:
    """Prefer PARAM.SFO while retaining conflicting local hints as unresolved."""
    sfo_serial = extract_title_id_from_sfo(sfo_payload) if sfo_payload else None
    path_serial = extract_ps3_serial(directory_or_filename)
    if sfo_serial and path_serial and sfo_serial != path_serial:
        return PS3TitleIdEvidence(serial=None, conflict=True)
    return PS3TitleIdEvidence(serial=sfo_serial or path_serial, conflict=False)
