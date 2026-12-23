# mypy: disable-error-code="name-defined"
# ruff: noqa: F403, F405
from handler.metadata.launchbox_handler import media as launchbox_media

from .base import *
from .provider_metadata import apply_raw_metadata, fetch_provider_metadata
from .shared import *


@protected_route(
    router.put,
    "/{id}",
    [Scope.ROMS_WRITE],
    responses={
        status.HTTP_404_NOT_FOUND: {},
        **PROVIDER_MEDIA_CONFLICT_RESPONSE,
        **ROM_VERSION_CONFLICT_RESPONSE,
    },
)
async def update_rom(
    request: Request,
    id: Annotated[int, PathVar(description="Rom internal id.", ge=1)],
    form_data: Annotated[RomUpdateForm, Depends(parse_rom_update_form)],
    metadata_locale: str | None = None,
    expected_version: datetime | None = None,
    artwork: Annotated[
        UploadFile | None,
        File(description="Custom artwork to set as cover."),
    ] = None,
    remove_cover: Annotated[
        bool,
        Query(description="Whether to remove the cover image for this rom."),
    ] = False,
    unmatch_metadata: Annotated[
        bool,
        Query(description="Whether to remove the metadata matches for this game."),
    ] = False,
) -> DetailedRomSchema:
    rom = db_rom_handler.get_rom(id)

    if not rom:
        raise RomNotFoundInDatabaseException(id)

    assert_rom_visible(request, rom)
    previous_metadata_assignments = capture_previous_metadata_assignments(rom)
    was_identified_before_manual_match = rom.is_identified

    from handler.metadata.manual_description_refresh import refresh_manual_descriptions
    from handler.metadata.metadata_locale import effective_metadata_locale

    captured_locale = effective_metadata_locale(metadata_locale)
    if expected_version is not None and to_utc(rom.updated_at) != to_utc(
        expected_version
    ):
        with sync_session() as session:
            raise_stale_version_conflict(session, rom, expected_version)
    if (
        not unmatch_metadata
        and not remove_cover
        and artwork is None
        and form_data.model_fields_set <= {"ss_id", "raw_ss_metadata", "steam_id"}
    ):
        for provider in ("ss", "steam"):
            field = provider + "_id"
            if (
                field in form_data.model_fields_set
                and getattr(rom, field)
                and (safe_int_or_none(getattr(form_data, field)) == getattr(rom, field))
            ):
                await refresh_manual_descriptions(
                    rom,
                    provider,
                    captured_locale,
                    expected_version or rom.updated_at,
                )
                return DetailedRomSchema.from_orm_with_request(
                    db_rom_handler.get_rom(id), request
                )

    new_fs_name = sanitize_filename(str(form_data.fs_name or rom.fs_name))
    should_update_fs = new_fs_name != rom.fs_name
    if should_update_fs:
        authorize_api_storage_operation(
            StorageOperation.RENAME, legacy_external_storage
        )

    if unmatch_metadata:
        db_rom_handler.update_rom(
            id,
            {
                "igdb_id": None,
                "steam_id": None,
                "sgdb_id": None,
                "moby_id": None,
                "ss_id": None,
                "ra_id": None,
                "launchbox_id": None,
                "hasheous_id": None,
                "tgdb_id": None,
                "flashpoint_id": None,
                "hltb_id": None,
                "libretro_id": None,
                "name": rom.fs_name,
                "name_sort_key": compute_name_sort_key(rom.fs_name),
                "summary": "",
                "url_screenshots": [],
                "path_screenshots": [],
                "path_cover_s": "",
                "path_cover_l": "",
                "url_cover": "",
                "url_manual": "",
                "slug": "",
                "igdb_metadata": {},
                "moby_metadata": {},
                "ss_metadata": {},
                "ra_metadata": {},
                "launchbox_metadata": {},
                "hasheous_metadata": {},
                "flashpoint_metadata": {},
                "hltb_metadata": {},
                "revision": "",
                "gamelist_metadata": {},
            },
        )

        rom = db_rom_handler.get_rom(id)
        if not rom:
            raise RomNotFoundInDatabaseException(id)

        db_rom_handler.invalidate_filter_values_cache()
        refresh_affected_smart_collections([id])
        return DetailedRomSchema.from_orm_with_request(rom, request)

    provided_fields = form_data.model_fields_set
    cleaned_data: dict[str, Any] = {
        "steam_id": (
            safe_int_or_none(form_data.steam_id)
            if "steam_id" in provided_fields
            else rom.steam_id
        ),
        "igdb_id": (
            safe_int_or_none(form_data.igdb_id)
            if "igdb_id" in provided_fields
            else rom.igdb_id
        ),
        "sgdb_id": (
            safe_int_or_none(form_data.sgdb_id)
            if "sgdb_id" in provided_fields
            else rom.sgdb_id
        ),
        "moby_id": (
            safe_int_or_none(form_data.moby_id)
            if "moby_id" in provided_fields
            else rom.moby_id
        ),
        "ss_id": (
            safe_int_or_none(form_data.ss_id)
            if "ss_id" in provided_fields
            else rom.ss_id
        ),
        "ra_id": (
            safe_int_or_none(form_data.ra_id)
            if "ra_id" in provided_fields
            else rom.ra_id
        ),
        "launchbox_id": (
            safe_int_or_none(form_data.launchbox_id)
            if "launchbox_id" in provided_fields
            else rom.launchbox_id
        ),
        "hasheous_id": (
            safe_int_or_none(form_data.hasheous_id)
            if "hasheous_id" in provided_fields
            else rom.hasheous_id
        ),
        "tgdb_id": (
            safe_int_or_none(form_data.tgdb_id)
            if "tgdb_id" in provided_fields
            else rom.tgdb_id
        ),
        "flashpoint_id": (
            form_data.flashpoint_id or None
            if "flashpoint_id" in provided_fields
            else rom.flashpoint_id
        ),
        "hltb_id": (
            safe_int_or_none(form_data.hltb_id)
            if "hltb_id" in provided_fields
            else rom.hltb_id
        ),
        "libretro_id": (
            form_data.libretro_id or None
            if "libretro_id" in provided_fields
            else rom.libretro_id
        ),
    }

    apply_raw_metadata(cleaned_data, rom, form_data, provided_fields)
    manual_igdb_media = await fetch_provider_metadata(
        cleaned_data, rom, form_data, captured_locale
    )

    name_value = (
        form_data.name
        if "name" in provided_fields
        else cleaned_data.get("name", rom.name)
    )
    cleaned_data.update(
        {
            "name": name_value,
            "summary": (
                form_data.summary
                if "summary" in provided_fields
                else cleaned_data.get("summary", rom.summary)
            ),
        }
    )

    if "name_sort_key" in provided_fields:
        # The edit form always echoes the current key back, so only act when the
        # user actually changed it: a value is a custom override, an empty value
        # reverts to deriving from the (possibly new) name. When unchanged, leave
        # it out so update_rom re-derives only if the stored key isn't custom.
        submitted = (form_data.name_sort_key or "").strip()
        if submitted != (rom.name_sort_key or "").strip():
            cleaned_data["name_sort_key"] = compute_name_sort_key(
                submitted or name_value
            )

    cleaned_data.update({"fs_name": new_fs_name})

    # Re-parse tags from the filename so region/language/revision/version/tags
    # stay in sync whenever the fs_name changes.
    if new_fs_name != rom.fs_name:
        parsed_tags = fs_rom_handler.parse_tags(new_fs_name)
        cleaned_data.update(
            {
                "regions": parsed_tags.regions,
                "languages": parsed_tags.languages,
                "tags": parsed_tags.other_tags,
                "revision": parsed_tags.revision,
                "version": parsed_tags.version,
            }
        )

    searched_cover_url: str | None = None
    if remove_cover:
        cleaned_data.update(await fs_resource_handler.remove_cover(rom))
        cleaned_data.update({"url_cover": ""})
    else:
        if artwork is not None and artwork.filename is not None:
            file_ext = validate_image_upload(artwork, label="Artwork")
            artwork_content = BytesIO(await artwork.read())
            (
                path_cover_l,
                path_cover_s,
            ) = await fs_resource_handler.store_artwork(rom, artwork_content, file_ext)

            cleaned_data.update(
                {
                    "url_cover": "",
                    "path_cover_s": path_cover_s,
                    "path_cover_l": path_cover_l,
                }
            )
        else:
            url_cover = (
                form_data.url_cover if "url_cover" in provided_fields else rom.url_cover
            )
            cover_changed = (
                "url_cover" in provided_fields and url_cover != rom.url_cover
            )
            if url_cover and url_cover.startswith("https://") and cover_changed:
                searched_cover_url = url_cover
            elif cover_changed and rom.active_owned_cover_media_id is None:
                try:
                    path_cover_s, path_cover_l = await fs_resource_handler.get_cover(
                        entity=rom,
                        overwrite=True,
                        url_cover=add_ss_auth_to_url(url_cover),
                    )
                    cleaned_data.update(
                        {
                            "url_cover": url_cover,
                            "path_cover_s": path_cover_s,
                            "path_cover_l": path_cover_l,
                        }
                    )
                except ValidationError as e:
                    raise HTTPException(status_code=400, detail=str(e)) from e

    url_manual = (
        form_data.url_manual if "url_manual" in provided_fields else rom.url_manual
    )
    try:
        path_manual = await fs_resource_handler.get_manual(
            rom=rom,
            overwrite=url_manual != rom.url_manual,
            url_manual=add_ss_auth_to_url(url_manual),
        )
        cleaned_data.update(
            {
                "url_manual": url_manual,
                "path_manual": path_manual,
            }
        )
    except ValidationError as e:
        log.error(f"Invalid manual URL in update_rom: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e)) from e

    # Handle RetroAchievements badges when the ID has changed
    if cleaned_data["ra_id"] and int(cleaned_data["ra_id"]) != rom.ra_id:
        for ach in cleaned_data.get("ra_metadata", {}).get("achievements", []):
            # Store both normal and locked version
            badge_url_lock = ach.get("badge_url_lock", None)
            badge_path_lock = ach.get("badge_path_lock", None)
            if badge_url_lock and badge_path_lock:
                await fs_resource_handler.store_ra_badge(
                    badge_url_lock, badge_path_lock
                )
            badge_url = ach.get("badge_url", None)
            badge_path = ach.get("badge_path", None)
            if badge_url and badge_path:
                await fs_resource_handler.store_ra_badge(badge_url, badge_path)

    # Handle special media files from Screenscraper when the ID has changed
    if cleaned_data["ss_id"] and int(cleaned_data["ss_id"]) != rom.ss_id:
        preferred_media_types = get_preferred_media_types()

        for media_type in preferred_media_types:
            # Remove old media files if the ss_id is changing
            if rom.ss_metadata and rom.ss_metadata.get(f"{media_type.value}_path"):
                await fs_resource_handler.remove_media_resources_path(
                    rom.platform_id,
                    rom.id,
                    media_type,
                )

            media_path = cleaned_data.get("ss_metadata", {}).get(
                f"{media_type.value}_path"
            )
            media_url = cleaned_data.get("ss_metadata", {}).get(
                f"{media_type.value}_url"
            )
            if media_path and media_url:
                await fs_resource_handler.store_media_file(
                    add_ss_auth_to_url(media_url),
                    media_path,
                )

    # Handle local media files from LaunchBox when the ID has changed
    if (
        cleaned_data["launchbox_id"]
        and int(cleaned_data["launchbox_id"]) != rom.launchbox_id
    ):
        preferred_media_types = launchbox_media.get_preferred_media_types()

        for media_type in preferred_media_types:
            # Remove old media files if the launchbox_id is changing
            if rom.launchbox_metadata and rom.launchbox_metadata.get(
                f"{media_type.value}_path"
            ):
                await fs_resource_handler.remove_media_resources_path(
                    rom.platform_id,
                    rom.id,
                    media_type,
                )

            media_path = cleaned_data.get("launchbox_metadata", {}).get(
                f"{media_type.value}_path"
            )
            media_url = cleaned_data.get("launchbox_metadata", {}).get(
                f"{media_type.value}_url"
            )
            if media_path and media_url:
                await fs_resource_handler.store_media_file(
                    media_url,
                    media_path,
                )

    log.debug(
        f"Updating {hl(cleaned_data.get('name', ''), color=BLUE)} [{hl(cleaned_data.get('fs_name', ''))}] with data {cleaned_data}"
    )
    from endpoints.roms.edited_cover import persist_rom_cover_edit

    await persist_rom_cover_edit(
        rom, id, cleaned_data, expected_version, searched_cover_url
    )
    if should_update_fs:
        try:
            await fs_rom_handler.rename_fs_rom(
                old_name=rom.fs_name,
                new_name=new_fs_name,
                fs_path=rom.fs_path,
            )
        except RomAlreadyExistsException as exc:
            log.error(exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=exc
            ) from exc

    # Update the rom files with the new fs_name
    if should_update_fs:
        for file in rom.files:
            db_rom_handler.update_rom_file(
                file.id,
                {
                    "file_name": file.file_name.replace(rom.fs_name, new_fs_name),
                    "file_path": file.file_path.replace(rom.fs_name, new_fs_name),
                },
            )

    rom = db_rom_handler.get_rom(id)
    if not rom:
        raise RomNotFoundInDatabaseException(id)

    rom, media_error = await finalize_manual_match(
        rom,
        manual_igdb_media,
        provided_fields,
        form_data,
        captured_locale,
        previous_metadata_assignments,
        was_identified=was_identified_before_manual_match,
    )

    db_rom_handler.invalidate_filter_values_cache()
    refresh_affected_smart_collections([id])
    if media_error is not None:
        raise provider_media_conflict(media_error.stage) from None
    # Catalog publication and first-selection locks intentionally hydrate only
    # the media aggregate. The endpoint response needs the established detail
    # aggregate, including user associations used by the serializer.
    response_rom = db_rom_handler.get_rom(id)
    if response_rom is None:
        raise RomNotFoundInDatabaseException(id)
    return DetailedRomSchema.from_orm_with_request(response_rom, request)
