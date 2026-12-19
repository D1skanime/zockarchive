"""Safe response projection and visibility loading for persisted download orders."""

from typing import NoReturn

from fastapi import HTTPException, Request, status

from endpoints.responses.download_transfer import (
    DownloadOrderAttemptResponse,
    DownloadOrderEntryResponse,
    DownloadOrderResponse,
)
from handler.auth.dependencies import assert_rom_visible
from handler.database import db_download_transfer_handler

_NOT_FOUND = "Download transfer session not found"


def _not_found() -> NoReturn:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=_NOT_FOUND)


def serialize_download_order(order) -> DownloadOrderResponse:
    """Project visible entry history without exposing dismissed audit rows."""
    plan_entries = {entry.id: entry for entry in order.manifest.order.entries}
    part_counts: dict[str, int] = {}
    for plan_entry in plan_entries.values():
        if plan_entry.kind.value == "transfer_part":
            part_counts[plan_entry.destination] = (
                part_counts.get(plan_entry.destination, 0) + 1
            )

    def entry_response(entry) -> DownloadOrderEntryResponse:
        plan_entry = plan_entries[entry.plan_entry_id]
        attempts = [
            DownloadOrderAttemptResponse(
                id=attempt.id,
                sequence=attempt.sequence,
                status=attempt.status.value,
                observed_bytes=attempt.observed_bytes,
                error_code=attempt.error_code,
                ended_at=attempt.ended_at,
            )
            for attempt in entry.attempts
        ]
        active_attempt = next(
            (attempt for attempt in reversed(attempts) if attempt.status == "active"),
            None,
        )
        latest_attempt = active_attempt or (attempts[-1] if attempts else None)
        return DownloadOrderEntryResponse(
            id=entry.id,
            plan_entry_id=plan_entry.public_id,
            ordinal=entry.ordinal,
            destination=plan_entry.destination,
            download_category=plan_entry.member.manifest_member.download_category.value,
            kind=plan_entry.kind.value,
            part_ordinal=(
                entry.ordinal + 1 if plan_entry.kind.value == "transfer_part" else None
            ),
            part_count=part_counts.get(plan_entry.destination),
            expected_bytes=entry.expected_bytes,
            status=entry.status.value,
            observed_bytes=latest_attempt.observed_bytes if latest_attempt else 0,
            durable_bytes=entry.durable_bytes,
            verified_bytes=entry.verified_bytes,
            error_code=latest_attempt.error_code if latest_attempt else None,
            attempts=attempts,
        )

    return DownloadOrderResponse(
        id=order.id,
        manifest_id=order.manifest_id,
        rom_id=order.rom_id,
        rom_name=order.rom.fs_name,
        platform_name=order.rom.platform_display_name,
        mode=order.mode.value,
        status=order.status.value,
        entries=[
            entry_response(entry)
            for entry in order.entries
            if entry.dismissed_at is None
        ],
    )


def load_visible_download_order(request: Request, order_id: str):
    """Load an owner order only after retaining the standard ROM visibility rule."""
    order = db_download_transfer_handler.get_order(order_id, request.user.id)
    if order is None:
        _not_found()
    assert_rom_visible(request, order.rom, not_found_detail=_NOT_FOUND)
    return order
