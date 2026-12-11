# mypy: disable-error-code="name-defined"
# ruff: noqa: F403, F405
from .base import *
from .listing_results import build_rom_page
from .shared import *


@protected_route(router.get, "", [Scope.ROMS_READ])
def get_roms(
    request: Request,
    with_char_index: Annotated[
        bool,
        Query(),
    ] = True,
    with_filter_values: Annotated[bool, Query()] = True,
    with_rom_id_index: Annotated[
        bool,
        Query(),
    ] = True,
    with_total: Annotated[
        bool,
        Query(),
    ] = True,
    search_term: Annotated[
        str | None,
        Query(),
    ] = None,
    platform_ids: Annotated[
        list[int] | None,
        Query(),
    ] = None,
    collection_id: Annotated[
        int | None,
        Query(description="Collection internal id.", ge=1),
    ] = None,
    virtual_collection_id: Annotated[
        str | None,
        Query(),
    ] = None,
    smart_collection_id: Annotated[
        int | None,
        Query(description="Smart collection internal id.", ge=1),
    ] = None,
    matched: Annotated[
        bool | None,
        Query(),
    ] = None,
    favorite: Annotated[
        bool | None,
        Query(),
    ] = None,
    duplicate: Annotated[
        bool | None,
        Query(),
    ] = None,
    last_played: Annotated[
        bool | None,
        Query(),
    ] = None,
    playable: Annotated[
        bool | None,
        Query(),
    ] = None,
    missing: Annotated[
        bool | None,
        Query(),
    ] = None,
    has_ra: Annotated[
        bool | None,
        Query(),
    ] = None,
    has_saves: Annotated[
        bool | None,
        Query(),
    ] = None,
    has_states: Annotated[
        bool | None,
        Query(),
    ] = None,
    verified: Annotated[
        bool | None,
        Query(),
    ] = None,
    has_soundtrack: Annotated[
        bool | None,
        Query(),
    ] = None,
    group_by_meta_id: Annotated[
        bool,
        Query(),
    ] = False,
    genres: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    themes: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    franchises: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    collections: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    companies: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    age_ratings: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    statuses: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    regions: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    languages: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    player_counts: Annotated[
        list[str] | None,
        Query(),
    ] = None,
    metadata_providers: Annotated[
        list[str] | None,
        Query(
            description=(
                "Matched metadata provider (igdb, moby, ss, ra, launchbox, hasheous,"
                " flashpoint, hltb, gamelist, libretro). Multiple values are allowed by"
                " repeating the parameter, and results that match any of the values"
                " will be returned."
            ),
        ),
    ] = None,
    tags: Annotated[
        list[str] | None,
        Query(
            description=(
                "Associated custom tag (parsed from the filename, e.g. Proto, Beta,"
                " Demo). Multiple values are allowed by repeating the parameter, and"
                " results that match any of the values will be returned."
            ),
        ),
    ] = None,
    genres_logic: Annotated[
        str,
        Query(),
    ] = "any",
    themes_logic: Annotated[
        str,
        Query(),
    ] = "any",
    franchises_logic: Annotated[
        str,
        Query(),
    ] = "any",
    collections_logic: Annotated[
        str,
        Query(),
    ] = "any",
    companies_logic: Annotated[
        str,
        Query(),
    ] = "any",
    age_ratings_logic: Annotated[
        str,
        Query(),
    ] = "any",
    regions_logic: Annotated[
        str,
        Query(),
    ] = "any",
    languages_logic: Annotated[
        str,
        Query(),
    ] = "any",
    statuses_logic: Annotated[
        str,
        Query(),
    ] = "any",
    player_counts_logic: Annotated[
        str,
        Query(),
    ] = "any",
    metadata_providers_logic: Annotated[
        str,
        Query(),
    ] = "any",
    tags_logic: Annotated[
        str,
        Query(),
    ] = "any",
    order_by: Annotated[
        str,
        Query(),
    ] = "",
    order_dir: Annotated[
        str,
        Query(),
    ] = "asc",
    updated_after: Annotated[
        datetime | None,
        Query(),
    ] = None,
    with_files: Annotated[
        bool,
        Query(),
    ] = False,
) -> CustomLimitOffsetPage[SimpleRomSchema]:
    perms = get_permissions(request)

    unfiltered_query, order_by_attr = db_rom_handler.get_roms_query(
        user_id=request.user.id,
        order_by=order_by.lower(),
        order_dir=order_dir.lower(),
        search_term=search_term,
    )
    query = db_rom_handler.filter_roms(
        query=unfiltered_query,
        user_id=request.user.id,
        hidden_platform_ids=perms.hidden_platform_ids,  # type: ignore
        hidden_rom_ids=perms.hidden_rom_ids,  # type: ignore
        platform_ids=platform_ids,
        collection_id=collection_id,
        virtual_collection_id=virtual_collection_id,
        smart_collection_id=smart_collection_id,
        search_term=search_term,
        matched=matched,
        favorite=favorite,
        duplicate=duplicate,
        last_played=last_played,
        playable=playable,
        has_ra=has_ra,
        has_saves=has_saves,
        has_states=has_states,
        missing=missing,
        verified=verified,
        has_soundtrack=has_soundtrack,
        genres=genres,
        themes=themes,
        franchises=franchises,
        collections=collections,
        companies=companies,
        age_ratings=age_ratings,
        statuses=statuses,
        regions=regions,
        languages=languages,
        player_counts=player_counts,
        metadata_providers=metadata_providers,
        tags=tags,
        genres_logic=genres_logic,
        themes_logic=themes_logic,
        franchises_logic=franchises_logic,
        collections_logic=collections_logic,
        companies_logic=companies_logic,
        age_ratings_logic=age_ratings_logic,
        regions_logic=regions_logic,
        languages_logic=languages_logic,
        statuses_logic=statuses_logic,
        player_counts_logic=player_counts_logic,
        metadata_providers_logic=metadata_providers_logic,
        tags_logic=tags_logic,
        group_by_meta_id=group_by_meta_id,
        updated_after=updated_after,
        include_file_stats=True,
    )
    is_unscoped_scope = not (
        search_term
        or platform_ids
        or collection_id
        or virtual_collection_id
        or smart_collection_id
    )
    is_unscoped = is_unscoped_scope and not (
        genres
        or themes
        or franchises
        or collections
        or companies
        or age_ratings
        or statuses
        or regions
        or languages
        or player_counts
        or metadata_providers
        or tags
        or updated_after
        or matched is not None
        or favorite is not None
        or duplicate is not None
        or last_played is not None
        or playable is not None
        or has_ra is not None
        or has_saves is not None
        or has_states is not None
        or missing is not None
        or verified is not None
        or has_soundtrack is not None
    )
    char_index_dict = {}
    if with_char_index:
        char_index_cache_key = build_unscoped_sidecar_cache_key(
            request.user.id, order_by, order_dir, group_by_meta_id, is_unscoped
        )
        char_index = db_rom_handler.with_char_index(
            query=query,
            order_by_attr=order_by_attr,
            order_dir=order_dir.lower(),
            cache_key=char_index_cache_key,
        )
        char_index_dict = {char: index for (char, index) in char_index}

    filter_values = RomFiltersDict(  # type: ignore[typeddict-item]
        genres=[],
        franchises=[],
        collections=[],
        companies=[],
        game_modes=[],
        age_ratings=[],
        player_counts=[],
        regions=[],
        languages=[],
        tags=[],
        genre_ids=[],
        theme_ids=[],
        platforms=[],
    )
    if with_filter_values:
        filter_query = db_rom_handler.filter_roms(
            query=unfiltered_query,
            user_id=request.user.id,
            hidden_platform_ids=list(perms.hidden_platform_ids),
            hidden_rom_ids=list(perms.hidden_rom_ids),
            platform_ids=platform_ids,
            collection_id=collection_id,
            virtual_collection_id=virtual_collection_id,
            smart_collection_id=smart_collection_id,
            search_term=search_term,
        )
        cache_key = build_unscoped_sidecar_cache_key(
            request.user.id, order_by, order_dir, group_by_meta_id, is_unscoped_scope
        )
        query_filters = db_rom_handler.with_filter_values(
            query=filter_query,
            cache_key=cache_key,
        )
        filter_values = RomFiltersDict(**query_filters)  # type: ignore[typeddict-item]
    rom_id_index: list[int] = []
    if with_rom_id_index:
        rom_id_index_cache_key = build_unscoped_sidecar_cache_key(
            request.user.id, order_by, order_dir, group_by_meta_id, is_unscoped
        )
        rom_id_index = db_rom_handler.get_rom_id_index(
            query=query, cache_key=rom_id_index_cache_key
        )
    return build_rom_page(
        request=request,
        query=query,
        with_files=with_files,
        last_played=bool(last_played),
        with_rom_id_index=with_rom_id_index,
        with_total=with_total,
        rom_id_index=rom_id_index,
        char_index_dict=char_index_dict,
        filter_values=filter_values,
        perms=perms,
    )
