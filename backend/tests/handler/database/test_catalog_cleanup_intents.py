from types import SimpleNamespace
from typing import cast

from handler.database.catalog_cleanup_intents import cleanup_deduplication_key
from models.catalog_lifecycle import OwnedCleanupKind, RetainedCatalogIdentity


def test_cleanup_key_distinguishes_reconnect_generations_and_resource_owner() -> None:
    retained = cast(RetainedCatalogIdentity, SimpleNamespace(id=2, version=1))

    first_resource = cleanup_deduplication_key(retained, OwnedCleanupKind.RESOURCE)
    first_screenshot = cleanup_deduplication_key(
        retained, OwnedCleanupKind.SCREENSHOT, resource_id=17
    )
    retained.version = 2
    second_resource = cleanup_deduplication_key(retained, OwnedCleanupKind.RESOURCE)
    second_screenshot = cleanup_deduplication_key(
        retained, OwnedCleanupKind.SCREENSHOT, resource_id=17
    )

    assert first_resource == "catalog:2:generation:1:resource"
    assert first_screenshot == "catalog:2:generation:1:screenshot:17"
    assert second_resource == "catalog:2:generation:2:resource"
    assert second_screenshot == "catalog:2:generation:2:screenshot:17"
    assert {first_resource, first_screenshot}.isdisjoint(
        {second_resource, second_screenshot}
    )
