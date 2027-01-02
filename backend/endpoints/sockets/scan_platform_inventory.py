"""Platform inventory reporting and firmware reconciliation for scans."""

from exceptions.fs_exceptions import FirmwareNotFoundException
from logger.formatter import BLUE, LIGHTYELLOW
from logger.formatter import highlight as hl
from logger.logger import log
from utils import emoji


async def scan_platform_firmware(
    platform,
    requested_rom_ids,
    folder_snapshot,
    socket_manager,
    scan_stats,
    fs_firmware_handler,
    identify_firmware,
    platform_schema,
):
    # Firmware reconciliation has platform-wide lifecycle effects. A
    # ROM-targeted operation must leave that unrelated inventory untouched.
    fs_firmware = []
    new_firmware = 0
    if not requested_rom_ids and folder_snapshot is None:
        try:
            fs_firmware = await fs_firmware_handler.get_firmware(platform.fs_slug)
        except FirmwareNotFoundException:
            fs_firmware = []

        if len(fs_firmware) == 0:
            log.warning(
                f"{hl(emoji.EMOJI_WARNING, color=LIGHTYELLOW)} No firmware found for {hl(platform.custom_name or platform.name, color=BLUE)}[{hl(platform.fs_slug)}]"
            )
        else:
            log.info(f"{hl(str(len(fs_firmware)))} firmware files found")

        for fs_fw in fs_firmware:
            new_firmware += await identify_firmware(
                platform=platform,
                fs_fw=fs_fw,
            )

    # `new_firmware_count` is scoped to this scan: the client reports what the
    # scan discovered, not the platform's total firmware library.
    await socket_manager.emit(
        "scan:scanning_platform",
        {
            **platform_schema.model_validate(platform).model_dump(
                include={
                    "id",
                    "name",
                    "display_name",
                    "slug",
                    "fs_slug",
                    "is_identified",
                }
            ),
            "new_firmware_count": new_firmware,
        },
    )

    # This reduces the number of socket emissions
    await scan_stats.increment(
        socket_manager=socket_manager,
        scanned_firmware=len(fs_firmware),
        new_firmware=new_firmware,
    )

    return fs_firmware


def report_missing_platform_content(
    platform,
    folder_snapshot,
    requested_rom_ids,
    filesystem_scope_path,
    fs_rom_names,
    missing_options,
    fs_firmware,
    db_rom_handler,
    db_firmware_handler,
):
    """Only reconcile absent items for a complete, unrestricted inventory."""
    missing_roms = (
        db_rom_handler.mark_missing_roms(platform.id, fs_rom_names, **missing_options)
        if folder_snapshot is None
        and not requested_rom_ids
        and filesystem_scope_path is None
        else []
    )
    if len(missing_roms) > 0:
        log.warning(f"{hl('Missing')} roms from filesystem:")
        for r in missing_roms:
            log.warning(f" - {r.fs_name}")

    missing_firmware = (
        db_firmware_handler.mark_missing_firmware(platform.id, fs_firmware)
        if not requested_rom_ids and folder_snapshot is None
        else []
    )
    if len(missing_firmware) > 0:
        log.warning(f"{hl('Missing')} firmware from filesystem:")
        for f in missing_firmware:
            log.warning(f" - {f}")


def apply_selected_scope(fs_roms, folder_snapshot, platform, get_fs_rom_handler):
    """Retain the mapping-relative identity of a directly selected child."""
    from handler.scan_operation_checkpoint import current_checkpoint_command

    checkpoint_command = current_checkpoint_command()
    selected_scope = (
        dict(checkpoint_command.options).get("relative_path")
        if checkpoint_command is not None
        else None
    )
    if folder_snapshot is None and selected_scope and len(fs_roms) == 1:
        # A directly selected mapping child is already rooted at that child, so
        # get_roms() cannot infer the full mapping-relative path from its name.
        # Preserve it for legacy-identity recovery and the quick-inventory fence.
        fs_roms[0]["scan_relative_path"] = selected_scope
        fs_roms[0][
            "logical_fs_path"
        ] = get_fs_rom_handler().get_logical_roms_fs_structure(platform.fs_slug)


def report_discovered_roms(fs_roms, log, highlight):
    """Report the inventory size before per-ROM processing starts."""
    from logger.formatter import LIGHTYELLOW
    from utils import emoji

    if not fs_roms:
        log.warning(
            f"{highlight(emoji.EMOJI_WARNING, color=LIGHTYELLOW)} No roms found, verify that the folder structure is correct"
        )
    else:
        log.info(f"{highlight(str(len(fs_roms)))} roms found in the file system")
