"""Serialize accounting of persistent inventory rows across all runs."""

from sqlalchemy import select

from models.scan_folder_inventory import FolderInventoryQuota


def reserve_rows(session, count: int, limit: int) -> bool:
    if type(count) is not int or count < 0 or type(limit) is not int or limit < 1:
        raise ValueError("invalid_inventory_quota")
    quota = session.scalar(
        select(FolderInventoryQuota)
        .where(FolderInventoryQuota.id == 1)
        .with_for_update()
    )
    if quota is None or quota.used_rows < 0:
        raise ValueError("inventory_quota_unavailable")
    if quota.used_rows + count > limit:
        return False
    quota.used_rows += count
    return True


def release_rows(session, count: int) -> None:
    if type(count) is not int or count < 0:
        raise ValueError("invalid_inventory_quota")
    quota = session.scalar(
        select(FolderInventoryQuota)
        .where(FolderInventoryQuota.id == 1)
        .with_for_update()
    )
    if quota is None or quota.used_rows < count:
        raise ValueError("inventory_quota_accounting_error")
    quota.used_rows -= count
