"""Bounded freshness coverage before a private inventory can be sealed.

Coverage is not an atomic filesystem snapshot. Callers must recheck relevant
evidence before publication because a read-only source can change at any time.
"""

from sqlalchemy import func, select

from handler.scan_folder_inventory_revalidate import revalidate_page
from models.scan_folder_inventory import FolderInventoryWork


def start_validation(session, run):
    unfinished = session.scalar(
        select(func.count())
        .select_from(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status != "classified",
        )
    )
    count = session.scalar(
        select(func.count())
        .select_from(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
        )
    )
    if unfinished or count != run.item_count or not count:
        return False
    run.status = "revalidating"
    run.complete = False
    return True


def validate_one_page(session, context, run):
    """Advance one page and report when all stored work has local coverage."""
    if run.status != "revalidating" or run.complete:
        raise ValueError("invalid_inventory_validation")
    work = session.scalar(
        select(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status == "pending",
            FolderInventoryWork.state == "revalidate",
        )
        .order_by(FolderInventoryWork.id)
        .limit(1)
    )
    if work is None:
        work = session.scalar(
            select(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.status == "classified",
            )
            .order_by(FolderInventoryWork.id)
            .limit(1)
        )
        if work is not None:
            work.state = "revalidate"
            work.status = "pending"
            work.cursor = 0
            work.signature = None
    if work is not None:
        return revalidate_page(session, context, run, work)
    validated = session.scalar(
        select(func.count())
        .select_from(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status == "validated",
        )
    )
    if validated != run.item_count:
        run.status = "refresh_required"
        return "refresh_required"
    run.status = "complete"
    run.complete = True
    return "complete"
