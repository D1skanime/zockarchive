"""Route registration for catalog removal and its post-commit maintenance."""

from collections.abc import Callable

from fastapi import Request

from decorators.auth import protected_route
from endpoints.responses.catalog_lifecycle import (
    CatalogRemovalErrorSchema,
    CatalogRemovalItemSchema,
    CatalogRemovalRequest,
    CatalogRemovalResponse,
)
from handler.auth.constants import Scope
from handler.auth.dependencies import assert_can, get_permissions
from handler.database import db_rom_handler
from handler.database.catalog_lifecycle_handler import CatalogLifecycleHandler
from logger.logger import log
from models.permission import PermAction, PermEntity
from utils.router import APIRouter


def register_catalog_removal_route(
    router: APIRouter,
    refresh_smart_collections: Callable[[list[int]], None],
) -> None:
    """Register the scoped removal route with its committed-cache follow-up."""

    @protected_route(router.post, "/remove-from-catalog", [Scope.ROMS_WRITE])
    async def remove_roms_from_catalog(
        request: Request,
        payload: CatalogRemovalRequest,
    ) -> CatalogRemovalResponse:
        """Remove active catalog visibility while retaining durable user value."""
        perms = get_permissions(request)
        assert_can(perms, PermEntity.ROMS, PermAction.DELETE)

        removed_ids: list[int] = []
        failed_ids: list[int] = []
        errors: list[CatalogRemovalErrorSchema] = []
        items: list[CatalogRemovalItemSchema] = []
        lifecycle = CatalogLifecycleHandler()

        for item in payload.items:
            rom_id = item.rom_id
            rom = db_rom_handler.get_rom(rom_id)
            if not rom or not perms.can_see_rom(rom.id, rom.platform_id):
                failed_ids.append(rom_id)
                errors.append(
                    CatalogRemovalErrorSchema(
                        rom_id=rom_id,
                        code="catalog_item_not_found",
                        message="Catalog item not found",
                    )
                )
                continue

            try:
                outcome = lifecycle.remove_from_catalog(
                    rom_id,
                    actor_user_id=request.user.id,
                    exclude_from_future_scans=item.exclude_from_future_scans,
                )
            except Exception:
                log.exception(f"Catalog removal failed for ROM {rom_id}")
                failed_ids.append(rom_id)
                errors.append(
                    CatalogRemovalErrorSchema(
                        rom_id=rom_id,
                        code="catalog_removal_failed",
                        message="Catalog removal failed",
                    )
                )
                continue

            if outcome is None:
                failed_ids.append(rom_id)
                errors.append(
                    CatalogRemovalErrorSchema(
                        rom_id=rom_id,
                        code="catalog_item_not_found",
                        message="Catalog item not found",
                    )
                )
                continue

            removed_ids.append(rom_id)
            items.append(
                CatalogRemovalItemSchema(
                    rom_id=outcome.rom_id,
                    retained_catalog_id=outcome.retained_catalog_id,
                    retained_saves=outcome.retained_saves,
                    retained_states=outcome.retained_states,
                    retained_play_sessions=outcome.retained_play_sessions,
                    cleanup_pending=outcome.cleanup_pending,
                    exact_exclusion_committed=outcome.exact_exclusion_committed,
                )
            )

        if removed_ids:
            try:
                db_rom_handler.invalidate_filter_values_cache()
            except Exception:
                log.error(
                    "Catalog removal filter cache invalidation failed after commit"
                )
            try:
                refresh_smart_collections(removed_ids)
            except Exception:
                log.error(
                    "Catalog removal smart collection refresh failed after commit"
                )

        return CatalogRemovalResponse(
            successful_items=len(removed_ids),
            failed_ids=failed_ids,
            errors=errors,
            items=items,
        )
