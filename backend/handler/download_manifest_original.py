"""HTTP representation helpers for unchanged manifest member files."""

from __future__ import annotations

from typing import Callable

from fastapi import HTTPException, status


def attachment_disposition(destination: str) -> str:
    """Build a safe attachment header from a persisted member destination."""
    from urllib.parse import quote

    filename = destination.rsplit("/", maxsplit=1)[-1]
    if not filename or any(ord(character) < 32 for character in filename):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Download manifest source is unavailable",
        )
    fallback = filename.encode("ascii", errors="ignore").decode("ascii") or "download"
    fallback = fallback.replace("\\", "\\\\").replace('"', '\\"')
    return (
        f'attachment; filename="{fallback}"; '
        f"filename*=UTF-8''{quote(filename, safe='')}"
    )


def original_file_range(
    range_header: str | None,
    if_range: str | None,
    if_match: str | None,
    *,
    size_bytes: int,
    etag: str,
    range_bounds: Callable[[str, int], tuple[int, int]],
    precondition_failed: Callable[[], None],
) -> tuple[int, int] | None:
    """Apply conditional Range semantics before opening the immutable source."""
    if if_match is not None and not if_match_matches(if_match, etag):
        precondition_failed()
    if range_header is None or (if_range is not None and if_range != etag):
        return None
    return range_bounds(range_header, size_bytes)


def original_file_headers(
    destination: str,
    etag: str,
    size_bytes: int,
    bounds: tuple[int, int] | None,
) -> tuple[dict[str, str], int, int, int]:
    """Build integer-safe headers for one unchanged original-file response."""
    start, end = bounds if bounds is not None else (0, max(size_bytes - 1, 0))
    content_length = end - start + 1 if size_bytes else 0
    headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-store",
        "Content-Disposition": attachment_disposition(destination),
        "Content-Length": str(content_length),
        "ETag": etag,
        "X-Accel-Buffering": "no",
    }
    response_status = status.HTTP_200_OK
    if bounds is not None:
        response_status = status.HTTP_206_PARTIAL_CONTENT
        headers["Content-Range"] = f"bytes {start}-{end}/{size_bytes}"
    return headers, response_status, start, content_length


def if_match_matches(condition: str, etag: str) -> bool:
    """Match only the current strong validator or RFC wildcard condition."""
    return any(candidate.strip() in {"*", etag} for candidate in condition.split(","))
