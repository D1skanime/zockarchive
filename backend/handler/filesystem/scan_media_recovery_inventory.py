"""Bounded discovery of terminal scan receipts."""

import itertools
import os
from uuid import UUID

from sqlalchemy import select

from decorators.database import begin_session
from exceptions.storage_exceptions import MissingStorageTargetError
from handler.filesystem.scan_media_manifest import RESERVED
from handler.filesystem.scan_media_traversal import open_directory
from handler.scan_operation_state import TERMINAL
from models.scan_operation import ScanOperation


def _children(storage, relative, limit=512):
    try:
        descriptor = open_directory(storage, relative)
    except MissingStorageTargetError:
        return []
    try:
        with os.scandir(descriptor) as entries:
            children = list(itertools.islice(entries, limit + 1))
        if len(children) > limit:
            raise ValueError("scan_media_recovery_receipt_limit")
        return children
    finally:
        os.close(descriptor)


@begin_session
def _recent_terminal_attempt_directories(limit, *, session=None):
    rows = session.execute(
        select(ScanOperation.id, ScanOperation.attempt_id)
        .where(
            ScanOperation.state.in_(TERMINAL),
            ScanOperation.attempt_id.is_not(None),
        )
        .order_by(ScanOperation.updated_at.desc())
        .limit(limit)
    ).all()
    directories = []
    for operation, attempt in rows:
        try:
            if str(UUID(operation)) != operation or str(UUID(attempt)) != attempt:
                continue
        except (TypeError, ValueError, AttributeError):
            continue
        directories.append(f"{RESERVED}/{operation}/{attempt}")
    return directories
