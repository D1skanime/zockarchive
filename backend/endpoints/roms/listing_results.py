"""Page serialization for the ROM listing route."""

# mypy: disable-error-code="name-defined"
# ruff: noqa: F403, F405
from .base import *
from .shared import CustomLimitOffsetPage


def build_rom_page(
    *,
    request: Request,
    query: Any,
    with_files: bool,
    last_played: bool,
    with_rom_id_index: bool,
    with_total: bool,
    rom_id_index: list[int],
    char_index_dict: dict[str, int],
    filter_values: RomFiltersDict,
    perms: Any,
) -> CustomLimitOffsetPage[SimpleRomSchema]:
    with sync_session.begin() as session:

        def transform(items: Sequence[Rom]) -> list[SimpleRomSchema]:
            rom_ids = [item.id for item in items]
            files_by_rom = (
                db_rom_handler.get_files_for_roms(rom_ids, session=session)
                if with_files
                else {}
            )
            siblings_by_rom = db_rom_handler.get_siblings_for_roms(
                rom_ids,
                user_id=request.user.id,
                session=session,
                hidden_platform_ids=list(perms.hidden_platform_ids),
                hidden_rom_ids=list(perms.hidden_rom_ids),
            )
            screenshot_by_rom: dict[int, str | None] = {}
            if last_played:
                latest_saves = db_save_handler.get_latest_saves_for_roms(
                    user_id=request.user.id, rom_ids=rom_ids, session=session
                )
                for item in items:
                    screenshot_by_rom[item.id] = continue_playing_screenshot(
                        item, latest_saves.get(item.id)
                    )
            result: list[SimpleRomSchema] = []
            for item in items:
                original_cover = item.url_cover
                if not original_cover:
                    media_by_id = {media.id: media for media in item.owned_media}
                    cover = next(
                        (
                            media_by_id.get(placement.media_id)
                            for placement in sorted(
                                item.owned_media_placements,
                                key=lambda placement: placement.position,
                            )
                            if placement.surface == RomOwnedMediaSurface.OVERVIEW
                        ),
                        None,
                    )
                    if (
                        cover is not None
                        and cover.role == RomOwnedMediaRole.ARTWORK
                        and cover.state == RomOwnedMediaState.ACTIVE
                        and cover.owned_path
                    ):
                        item.url_cover = f"/api/roms/{item.id}/media/{cover.id}/content"
                result.append(
                    SimpleRomSchema.from_orm_with_request(
                        db_rom=item,
                        request=request,
                        files=files_by_rom.get(item.id, []),
                        siblings=siblings_by_rom.get(item.id, []),
                        screenshot_path=screenshot_by_rom.get(item.id),
                    )
                )
                item.url_cover = original_cover
            return result

        params = resolve_params()
        page_query = query.options(
            selectinload(Rom.components.and_(RomComponent.kind != "folder")).options(
                selectinload(RomComponent.manifest_members),
                selectinload(RomComponent.component_metadata),
                selectinload(RomComponent.owned_media).selectinload(
                    RomComponentOwnedMedia.placements
                ),
                selectinload(RomComponent.local_media),
            ),
            selectinload(Rom.owned_media),
            selectinload(Rom.owned_media_placements),
        )
        if with_rom_id_index:
            page_ids = list(rom_id_index[params.offset : params.offset + params.limit])
            if page_ids:
                page_rows = session.scalars(
                    page_query.where(Rom.id.in_(page_ids))
                ).all()
                rows_by_id = {rom.id: rom for rom in page_rows}
                page_items = [
                    rows_by_id[item_id] for item_id in page_ids if item_id in rows_by_id
                ]
            else:
                page_items = []
        else:
            page_items = list(
                session.scalars(
                    page_query.offset(params.offset).limit(params.limit)
                ).all()
            )
        total = (
            len(rom_id_index)
            if with_rom_id_index
            else (
                db_rom_handler.get_rom_count(query=query, session=session)
                if with_total
                else None
            )
        )
        return CustomLimitOffsetPage.create(
            transform(page_items),
            params,
            total=total,
            char_index=char_index_dict,
            rom_id_index=list(rom_id_index),
            filter_values=filter_values,
        )
