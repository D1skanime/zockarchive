import asyncio
from typing import cast

from fastapi import HTTPException, Request, Response, status

from decorators.auth import protected_route
from endpoints.responses.search import SearchCoverSchema, SearchRomSchema
from exceptions.endpoint_exceptions import SGDBInvalidAPIKeyException
from handler.auth.constants import Scope
from handler.auth.dependencies import get_permissions
from handler.database import db_rom_handler
from handler.metadata import (
    meta_flashpoint_handler,
    meta_igdb_handler,
    meta_launchbox_handler,
    meta_libretro_handler,
    meta_moby_handler,
    meta_sgdb_handler,
    meta_ss_handler,
    meta_steam_handler,
)
from handler.metadata.flashpoint_handler import FlashpointRom
from handler.metadata.igdb_contracts import IGDBRom
from handler.metadata.launchbox_handler.types import LaunchboxRom
from handler.metadata.learning.features import original_source_context
from handler.metadata.libretro_handler import LibretroRom
from handler.metadata.manual_match_search_variants import (
    search_missing_provider_variants,
)
from handler.metadata.moby_handler import MobyGamesRom
from handler.metadata.ss_handler import SSRom
from handler.scan_handler import (
    MetadataSource,
    get_main_platform_igdb_id,
    get_priority_ordered_metadata_sources,
)
from logger.formatter import BLUE, CYAN
from logger.formatter import highlight as hl
from logger.logger import log
from utils import emoji
from utils.router import APIRouter

router = APIRouter(
    prefix="/search",
    tags=["search"],
)


@protected_route(router.get, "/roms", [Scope.ROMS_READ])
async def search_rom(
    request: Request,
    response: Response,
    rom_id: int,
    search_term: str | None = None,
    search_by: str = "name",
    metadata_locale: str | None = None,
) -> list[SearchRomSchema]:
    """Search for rom in metadata providers

    Args:
        request (Request): FastAPI request
        rom_id (int): Rom ID
        source (str): Source of the rom
        search_term (str, optional): Search term. Defaults to None.
        search_by (str, optional): Search by name or ID. Defaults to "name".
        search_extended (bool, optional): Search extended info. Defaults to False.

    Returns:
        list[SearchRomSchema]: List of matched roms
    """

    if (
        not meta_igdb_handler.is_enabled()
        and not meta_ss_handler.is_enabled()
        and not meta_moby_handler.is_enabled()
        and not meta_flashpoint_handler.is_enabled()
        and not meta_launchbox_handler.is_cloud_enabled()
        and not meta_steam_handler.is_enabled()
        and not meta_sgdb_handler.is_enabled()
    ):
        log.error("Search error: No metadata providers enabled")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No metadata providers enabled",
        )

    rom = db_rom_handler.get_rom(rom_id)
    if not rom:
        return []

    # Treat a rom hidden from the caller as non-existent.
    if request.user.is_authenticated and not get_permissions(request).can_see_rom(
        rom.id, rom.platform_id
    ):
        return []

    from handler.metadata.metadata_locale import effective_metadata_locale

    captured_locale = effective_metadata_locale(metadata_locale)
    search_term = search_term or rom.fs_name_no_tags
    if not search_term:
        return []
    # The edited query only asks providers for candidates.  Learning must stay
    # tied to the immutable source context that the operator actually matched,
    # otherwise a spelling entered into this dialog could bypass sequel, serial,
    # edition, region, or language safeguards captured from the ROM filename.
    learning_source_context = original_source_context(rom.fs_name, rom.fs_name_no_tags)

    log.info(
        f"{emoji.EMOJI_MAGNIFYING_GLASS_TILTED_RIGHT} Searching metadata providers..."
    )

    log.info(f"Searching by {hl(search_by.lower(), color=CYAN)}:")
    log.info(
        f"{emoji.EMOJI_VIDEO_GAME} {hl(rom.platform_display_name, color=BLUE)} [{rom.platform_fs_slug}]: {hl(search_term)}[{rom.fs_name}]"
    )

    igdb_matched_roms: list[IGDBRom] = []
    moby_matched_roms: list[MobyGamesRom] = []
    ss_matched_roms: list[SSRom] = []
    flashpoint_matched_roms: list[FlashpointRom] = []
    launchbox_matched_roms: list[LaunchboxRom] = []
    steam_matched_roms = []
    sgdb_matched_roms = []

    if search_by.lower() == "id":
        try:
            igdb_rom, moby_rom, ss_rom, lb_rom, steam_rom, sgdb_rom = (
                await asyncio.gather(
                    meta_igdb_handler.get_matched_rom_by_id(rom, int(search_term)),
                    meta_moby_handler.get_matched_rom_by_id(int(search_term)),
                    meta_ss_handler.get_matched_rom_by_id(
                        rom, int(search_term), metadata_locale=captured_locale
                    ),
                    meta_launchbox_handler.get_matched_rom_by_id(int(search_term)),
                    meta_steam_handler.get_rom_by_id(
                        int(search_term),
                        rom.platform_slug,
                        metadata_locale=captured_locale,
                    ),
                    meta_sgdb_handler.get_rom_by_id(int(search_term)),
                )
            )
        except ValueError as exc:
            log.error(f"Search error: invalid ID '{search_term}'")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Tried searching by ID, but '{search_term}' is not a valid ID",
            ) from exc
        else:
            igdb_matched_roms = [igdb_rom] if igdb_rom else []
            moby_matched_roms = [moby_rom] if moby_rom else []
            ss_matched_roms = [ss_rom] if ss_rom else []
            steam_matched_roms = [steam_rom] if steam_rom else []
            launchbox_matched_roms = [lb_rom] if lb_rom else []
            sgdb_matched_roms = [sgdb_rom] if sgdb_rom else []
    elif search_by.lower() == "name":
        outcomes, provider_failures = await search_missing_provider_variants(
            search_term,
            {
                "igdb": lambda term: meta_igdb_handler.get_matched_roms_by_name(
                    rom, term, get_main_platform_igdb_id(rom.platform)
                ),
                "moby": lambda term: meta_moby_handler.get_matched_roms_by_name(
                    term, rom.platform.moby_id
                ),
                "ss": lambda term: meta_ss_handler.get_matched_roms_by_name(
                    rom,
                    term,
                    rom.platform.ss_id,
                    metadata_locale=captured_locale,
                ),
                "flashpoint": lambda term: meta_flashpoint_handler.get_matched_roms_by_name(
                    term, rom.platform.slug
                ),
                "launchbox": lambda term: meta_launchbox_handler.get_matched_roms_by_name(
                    term, rom.platform.slug
                ),
                "steam": lambda term: meta_steam_handler.get_matched_roms_by_name(
                    term, rom.platform_slug, metadata_locale=captured_locale
                ),
                "sgdb": lambda term: meta_sgdb_handler.get_matched_roms_by_name(term),
            },
            {
                "igdb": "igdb_id",
                "moby": "moby_id",
                "ss": "ss_id",
                "flashpoint": "flashpoint_id",
                "launchbox": "launchbox_id",
                "steam": "steam_id",
                "sgdb": "sgdb_id",
            },
            {
                "igdb": meta_igdb_handler.is_enabled(),
                "moby": meta_moby_handler.is_enabled(),
                "ss": meta_ss_handler.is_enabled(),
                "flashpoint": meta_flashpoint_handler.is_enabled(),
                "launchbox": meta_launchbox_handler.is_enabled(),
                "steam": meta_steam_handler.is_enabled(),
                "sgdb": meta_sgdb_handler.is_enabled(),
            },
            tuple(filter(None, (rom.name, *rom.alternative_names))),
        )
        if provider_failures:
            response.headers["X-ZockArchive-Provider-Warnings"] = ",".join(
                provider_failures
            )
        igdb_matched_roms = cast(list[IGDBRom], outcomes["igdb"].candidates)
        moby_matched_roms = cast(list[MobyGamesRom], outcomes["moby"].candidates)
        ss_matched_roms = cast(list[SSRom], outcomes["ss"].candidates)
        flashpoint_matched_roms = cast(
            list[FlashpointRom], outcomes["flashpoint"].candidates
        )
        launchbox_matched_roms = cast(
            list[LaunchboxRom], outcomes["launchbox"].candidates
        )
        steam_matched_roms = outcomes["steam"].candidates
        sgdb_matched_roms = outcomes["sgdb"].candidates

    merged_dict: dict[str, dict] = {}

    source_configs = {
        MetadataSource.IGDB: (
            igdb_matched_roms,
            meta_igdb_handler,
            "igdb_id",
            "igdb_url_cover",
        ),
        MetadataSource.MOBY: (
            moby_matched_roms,
            meta_moby_handler,
            "moby_id",
            "moby_url_cover",
        ),
        MetadataSource.FLASHPOINT: (
            flashpoint_matched_roms,
            meta_flashpoint_handler,
            "flashpoint_id",
            "flashpoint_url_cover",
        ),
        MetadataSource.LAUNCHBOX: (
            launchbox_matched_roms,
            meta_launchbox_handler,
            "launchbox_id",
            "launchbox_url_cover",
        ),
        MetadataSource.SS: (ss_matched_roms, meta_ss_handler, "ss_id", "ss_url_cover"),
        MetadataSource.STEAM: (
            steam_matched_roms,
            meta_steam_handler,
            "steam_id",
            "steam_url_cover",
        ),
        MetadataSource.SGDB: (
            sgdb_matched_roms,
            meta_sgdb_handler,
            "sgdb_id",
            "sgdb_url_cover",
        ),
    }

    ordered_sources = get_priority_ordered_metadata_sources(
        metadata_sources=list(source_configs.keys()), priority_type="metadata"
    )

    fallback_ids_by_source: dict[MetadataSource, frozenset[str]] = (
        {
            source: outcomes[source.value].fallback_ids
            for source in source_configs
            if source != MetadataSource.SGDB
        }
        if search_by.lower() == "name"
        else {}
    )
    canonical_search_key = meta_igdb_handler.normalize_search_term(
        search_term, remove_articles=False
    )
    for meta_source in ordered_sources:
        source_matched_roms, meta_handler, id_key, cover_key = source_configs[
            meta_source
        ]
        for source_rom in source_matched_roms:  # trunk-ignore(mypy/attr-defined)
            if source_rom[id_key]:
                normalized_name = meta_handler.normalize_search_term(
                    source_rom.get("name", ""),
                    remove_articles=False,
                )
                result_key = (
                    f"sgdb:{source_rom[id_key]}"
                    if meta_source == MetadataSource.SGDB
                    else normalized_name
                )
                if str(source_rom[id_key]) in fallback_ids_by_source.get(
                    meta_source, frozenset()
                ):
                    result_key = canonical_search_key
                merged_dict[result_key] = {
                    **source_rom,
                    "is_identified": True,
                    "is_unidentified": False,
                    "platform_id": rom.platform_id,
                    cover_key: source_rom.get("url_cover", ""),
                    **merged_dict.get(result_key, {}),
                }

    async def get_libretro_rom(result_key: str, name: str) -> tuple[str, LibretroRom]:
        return result_key, await meta_libretro_handler.get_rom(name, rom.platform.slug)

    provider_names = [
        (result_key, result["name"])
        for result_key, result in merged_dict.items()
        if not result_key.startswith("sgdb:")
    ]
    libretro_roms = await asyncio.gather(
        *[get_libretro_rom(result_key, name) for result_key, name in provider_names]
    )

    for name, libretro_rom in libretro_roms:
        if libretro_rom["libretro_id"]:
            merged_dict[name] = {
                **merged_dict[name],
                "libretro_id": libretro_rom.get("libretro_id", ""),
                "libretro_url_cover": libretro_rom.get("url_cover", ""),
            }

    matched_roms: list = list(merged_dict.values())

    # This is a local presentation ranking only. Provider fetching and existing
    # manual associations are complete before we attach conservative evidence.
    from handler.metadata.learning import (
        MAX_CANDIDATES,
        LearningOutcome,
        LocalLearningRanker,
        MetadataLearningRepository,
        extract_features,
        has_dominating_candidate_evidence,
        has_meaningful_context_overlap,
    )

    try:
        learning = MetadataLearningRepository()
        learning.ensure_current_state()
        state = learning.model_state()
        ranker = LocalLearningRanker(
            state.coefficients if state else None,
            trained=bool(state and state.trained_at),
        )
        exact = learning.exact_link(
            platform_id=rom.platform_id, source_context=learning_source_context
        )
        learned_candidates = learning.candidates(
            platform_id=rom.platform_id,
            source_context=learning_source_context,
            limit=MAX_CANDIDATES,
        )
    except Exception:
        # A migration/rebuild fault must leave the existing provider search intact.
        ranker, exact, learned_candidates = LocalLearningRanker(), None, ()
    evaluated_candidates = []
    for candidate in matched_roms:
        features = extract_features(learning_source_context, candidate["name"])
        matching_evidence = tuple(
            evidence
            for evidence in learned_candidates
            if str(candidate.get(f"{evidence.provider}_id")) == evidence.provider_id
        )
        independent_evidence_count = len(
            {evidence.source_context for evidence in matching_evidence}
        )
        has_context_overlap = any(
            has_meaningful_context_overlap(
                learning_source_context, evidence.source_context
            )
            for evidence in matching_evidence
        )
        outcome = ranker.score(features, evidence_count=independent_evidence_count)
        if outcome.level == "suggestion" and not has_context_overlap:
            outcome = LearningOutcome(
                "open", outcome.score, ("insufficient_source_context_overlap",)
            )
        is_exact = exact is not None and (
            str(candidate.get(f"{exact.provider}_id")) == exact.provider_id
        )
        evaluated_candidates.append((candidate, features, outcome, is_exact))
    all_features = [features for _, features, _, _ in evaluated_candidates]
    for candidate, features, outcome, is_exact in evaluated_candidates:
        if (
            not is_exact
            and outcome.level == "suggestion"
            and has_dominating_candidate_evidence(features, all_features)
        ):
            # A generic learned coefficient must not bless every compatible
            # candidate. Keep alternatives open when another provider result
            # has strictly stronger lexical support in the same bounded set.
            outcome = LearningOutcome("open", outcome.score, ())
        candidate["learning_level"] = "exact" if is_exact else outcome.level
        candidate["learning_score"] = outcome.score
        candidate["learning_reasons"] = (
            ["learned_from_correction", "matching_platform"]
            if is_exact
            else list(outcome.reasons)
        )
    learning_priority = {"exact": 2, "suggestion": 1, "open": 0}
    matched_roms.sort(
        key=lambda candidate: (
            learning_priority.get(candidate["learning_level"], 0),
            candidate["learning_score"] or 0,
        ),
        reverse=True,
    )

    log.info("Results:")
    for m_rom in matched_roms:
        log.info(f"\t - {m_rom['name']}")

    return matched_roms


@protected_route(router.get, "/cover", [Scope.ROMS_READ])
async def search_cover(
    request: Request,
    search_term: str = "",
) -> list[SearchCoverSchema]:
    if not meta_sgdb_handler.is_enabled():
        log.error("Search error: No SteamGridDB enabled")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No SteamGridDB enabled",
        )

    try:
        covers = await meta_sgdb_handler.get_details(search_term=search_term)
    except SGDBInvalidAPIKeyException as err:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid SGDB API key"
        ) from err

    return [SearchCoverSchema.model_validate(cover) for cover in covers]
