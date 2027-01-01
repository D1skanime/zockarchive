"""Count the targeted ROMs visible to a bounded scan."""


def count_target_roms(
    platforms_to_scan,
    db_platforms_by_slug,
    requested_rom_ids,
    page_identities,
    db_rom_handler,
):
    total = 0
    for platform_slug in platforms_to_scan:
        platform = db_platforms_by_slug.get(platform_slug)
        if platform is None:
            continue
        total += sum(
            rom.id in requested_rom_ids
            and (
                page_identities is None or (rom.fs_path, rom.fs_name) in page_identities
            )
            for rom in db_rom_handler.get_physical_roms_scalar(
                platform_ids=[platform.id]
            )
        )
    return total
