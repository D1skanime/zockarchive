"""Save response, device and filename helpers."""

import os
import re
from collections.abc import Sequence
from datetime import datetime, timezone

from fastapi import HTTPException, status

from endpoints.responses.assets import SaveSchema
from endpoints.responses.device import DeviceSyncSchema
from handler.auth.constants import Scope
from handler.database import (
    db_device_handler,
    db_device_save_sync_handler,
    db_sync_session_handler,
)
from logger.logger import log
from models.assets import Save
from models.device import Device
from models.device_save_sync import DeviceSaveSync
from utils.datetime import to_utc


def _build_save_schema(
    save: Save,
    syncs: Sequence[tuple[DeviceSaveSync, str | None]] = (),
    device: Device | None = None,
) -> SaveSchema:
    """Attach one ``DeviceSyncSchema`` per device that has synced this save.

    ``syncs`` is the full list of sync rows (paired with device name) for this
    save across every device, so clients can attribute the save to its creator.
    ``device`` is the caller's device, when supplied: its entry is emitted first
    for stable ordering and old-client compatibility, and a placeholder entry is
    synthesized when the caller has not yet synced this save.
    """
    save_schema = SaveSchema.model_validate(save)

    save_updated = to_utc(save.updated_at)
    caller_present = False
    entries: list[DeviceSyncSchema] = []
    for sync, device_name in syncs:
        if device and sync.device_id == device.id:
            caller_present = True
        entries.append(
            DeviceSyncSchema(
                device_id=sync.device_id,
                device_name=device_name,
                last_synced_at=sync.last_synced_at,
                is_untracked=sync.is_untracked,
                is_current=to_utc(sync.last_synced_at) >= save_updated,
            )
        )

    if device and not caller_present:
        entries.append(
            DeviceSyncSchema(
                device_id=device.id,
                device_name=device.name,
                last_synced_at=save.updated_at,
                is_untracked=False,
                is_current=False,
            )
        )

    if device:
        entries.sort(key=lambda entry: entry.device_id != device.id)

    save_schema.device_syncs = entries
    return save_schema


def _syncs_for_save(
    save_id: int, device: Device | None
) -> list[tuple[DeviceSaveSync, str | None]]:
    """Fetch every device sync for a single save when a device is in context.

    Device attribution is only meaningful to a device-scoped caller, so callers
    without a device get an empty list and no query is issued.
    """
    if not device:
        return []
    return db_device_save_sync_handler.get_syncs_for_saves([save_id]).get(save_id, [])


DATETIME_TAG_PATTERN = re.compile(r" \[\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}\]")


def _apply_datetime_tag(filename: str) -> str:
    name, ext = os.path.splitext(filename)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")

    if DATETIME_TAG_PATTERN.search(name):
        name = DATETIME_TAG_PATTERN.sub("", name)

    return f"{name} [{timestamp}]{ext}"


def _resolve_device(
    device_id: str | None,
    user_id: int,
    scopes: set[str] | None = None,
    required_scope: Scope | None = None,
) -> Device | None:
    if not device_id:
        return None

    if required_scope and scopes and required_scope not in scopes:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    device = db_device_handler.get_device(device_id=device_id, user_id=user_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device with ID {device_id} not found",
        )
    return device


def _increment_session_counter(session_id: int, user_id: int) -> None:
    try:
        db_sync_session_handler.increment_operations_completed(
            session_id=session_id,
            user_id=user_id,
        )
    except Exception:
        log.warning(f"Failed to update sync session {session_id}", exc_info=True)
