"""Compatibility support shared by cached and streamed ZIP writers."""

from __future__ import annotations

import functools
import zipfile


def ensure_zipfile_writable() -> None:
    """Keep ZIP output compatible with the optional Inflate64 reader patch."""
    current = zipfile._get_compressor  # type: ignore[attr-defined]
    if getattr(current, "_romm_compresslevel_safe", False):
        return
    try:
        current(zipfile.ZIP_STORED, None)
        return
    except TypeError:
        pass

    @functools.wraps(current)
    def get_compressor(compress_type, compresslevel=None):
        return current(compress_type)

    get_compressor._romm_compresslevel_safe = True  # type: ignore[attr-defined]
    zipfile._get_compressor = get_compressor  # type: ignore[attr-defined,assignment]
