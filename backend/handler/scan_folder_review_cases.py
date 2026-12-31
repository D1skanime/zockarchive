"""Select folder-review cases whose current inventory state allows review."""

from sqlalchemy import and_, or_

from models.scan_folder_inventory import FolderInventoryWork


def reviewable_folder_work():
    return or_(
        FolderInventoryWork.status == "pending_review",
        and_(
            FolderInventoryWork.status == "validated",
            FolderInventoryWork.reason.in_(
                ("local_confirmed_collection", "local_confirmed_single_game")
            ),
        ),
        and_(
            FolderInventoryWork.status == "classified",
            FolderInventoryWork.reason == "local_confirmed_single_game",
        ),
    )
