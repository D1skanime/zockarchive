"""Review isolated collection inventory for the catalog race fixture."""


def inspect_collection_inventory(admin_user, command):
    import json

    from tests.handler.scan_regression_support import use_reviewable_cartridge_mapping

    from handler.database.base_handler import sync_session
    from handler.scan_folder_inventory import (
        begin_folder_inventory,
        continue_folder_inventory,
    )
    from handler.scan_folder_review import get_review_inventory
    from models.storage import PlatformStorageMapping

    use_reviewable_cartridge_mapping(command)
    with sync_session.begin() as session:
        mapping = session.get(
            PlatformStorageMapping, command["commands"][0]["mapping_id"]
        )
        mapping.platform.slug = mapping.platform.fs_slug = "gb"
        mapping_id, revision = mapping.id, mapping.version
    run = begin_folder_inventory(mapping_id, revision, admin_user.id, "DE - Version")
    for _ in range(20):
        run = continue_folder_inventory(
            mapping_id, revision, admin_user.id, run.run_id, run.generation
        )
        if run.complete or run.status not in {"pending", "revalidating"}:
            break
    page = get_review_inventory(
        mapping_id,
        revision,
        admin_user.id,
        run.run_id,
        run.generation,
        "DE - Version",
        None,
    )
    print(
        "ZA_UAT "
        + json.dumps(
            {
                "event": "collection_inventory",
                "status": page["status"],
                "complete": page["complete"],
                "cases": page["cases"],
                "candidates": page["candidates"],
            }
        ),
        flush=True,
    )
    assert page["complete"] and not page["cases"]
