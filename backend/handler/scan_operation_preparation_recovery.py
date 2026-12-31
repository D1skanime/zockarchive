"""Recovery eligibility for an unfinished folder inventory."""

from handler.storage.read_context import MappingReadContext


def _can_resume_folder_preparation(execution):
    """Resume a recorded pre-scan listing only before any game publication."""
    checkpoint = execution.get("checkpoint", {})
    references = checkpoint.get("folder_inventories")
    if checkpoint.get("folder_scan_started") is not False or not isinstance(
        references, dict
    ):
        return False
    from sqlalchemy import select

    from handler.database.base_handler import sync_session
    from models.scan_operation import ScanOperationItem

    with sync_session() as session:
        if (
            session.scalar(
                select(ScanOperationItem.id)
                .where(ScanOperationItem.operation_id == execution["id"])
                .limit(1)
            )
            is not None
        ):
            return False
    commands = execution.get("command", {}).get("commands", [])
    if not commands:
        return False
    for data in commands:
        MappingReadContext(data["mapping_id"], data["expected_revision"]).validate()
    return True
