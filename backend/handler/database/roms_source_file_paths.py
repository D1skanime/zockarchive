"""Preserve file identities when a mapped scan gains its logical prefix."""

from pathlib import PurePosixPath


def previous_relative_path(logical_root: str, file_path: str) -> str | None:
    """Locate the former handler-relative spelling under the same ROM owner."""
    if not logical_root:
        return None
    try:
        return str(PurePosixPath(file_path).relative_to(PurePosixPath(logical_root)))
    except ValueError:
        return None
