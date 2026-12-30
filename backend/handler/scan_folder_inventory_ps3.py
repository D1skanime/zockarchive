"""Recognize a PS3 game only from a mapping-backed marker and safe root."""

import json
from pathlib import PurePosixPath

from sqlalchemy import select

from exceptions.storage_exceptions import StorageResolutionError
from handler.filesystem.storage_policy import StorageOperation
from handler.scan_collection_policy import digest_path
from models.scan_folder_inventory import FolderInventoryObservation


def prepare_ps3(session, context, run, work):
    """Queue every descendant for evidence when the game marker is present."""
    state = json.loads(work.signature)
    marker_dir = (PurePosixPath(work.relative_path) / "PS3_GAME").as_posix()
    marker = session.scalar(
        select(FolderInventoryObservation).where(
            FolderInventoryObservation.work_id == work.id,
            FolderInventoryObservation.path_digest == digest_path(marker_dir),
            FolderInventoryObservation.kind == "directory",
        )
    )
    if marker is None or marker.relative_path != marker_dir:
        return "absent"
    if state["descriptors"] or state["other"] > 1:
        return "invalid"
    if state["other"]:
        file = session.scalar(
            select(FolderInventoryObservation)
            .where(
                FolderInventoryObservation.work_id == work.id,
                FolderInventoryObservation.kind == "file",
            )
            .limit(1)
        )
        if (
            file is None
            or PurePosixPath(file.relative_path).name.upper() != "PS3_DISC.SFB"
        ):
            return "invalid"
    marker_path = (PurePosixPath(marker_dir) / "PARAM.SFO").as_posix()
    try:
        with context.open(StorageOperation.READ, marker_path) as capability:
            with capability.binary_file() as source:
                if not source.read(1):
                    return "invalid"
    except (OSError, StorageResolutionError):
        return "invalid"
    state["force_game"] = True
    work.state = "expand"
    work.status = "pending"
    work.signature = json.dumps(state, separators=(",", ":"))
    return "game"
