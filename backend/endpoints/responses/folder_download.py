"""Server-owned eligibility for the shared large-game download flow."""

from typing import Literal

from pydantic import Field

from endpoints.responses.base import BaseModel
from handler.filesystem.folder_download import (
    SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES,
    has_shared_download_single_file,
)
from models.rom import Rom, RomComponentKind


class FolderDownloadCapabilitySchema(BaseModel):
    """Safe aggregate for a shared-download source with recorded size evidence."""

    state: Literal["ready", "preparable"] = "ready"
    source_kind: Literal["file", "folder"]
    member_count: int = Field(ge=0)
    total_size_bytes: int = Field(ge=0)


def meets_shared_download_threshold(total_size_bytes: int, member_count: int) -> bool:
    """Apply the one server-owned whole-game threshold to verified facts."""
    return total_size_bytes >= SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES or member_count > 20


def prepare_download_components(rom: Rom) -> None:
    """Project only PC download components into schemas shared by list responses."""
    rom.download_components = [  # type: ignore[assignment]
        component
        for component in rom.components
        if component.kind is not RomComponentKind.FOLDER
    ]


def shared_download_capability(rom: Rom) -> FolderDownloadCapabilitySchema | None:
    """Return only persisted exact-size evidence safe for whole-source delivery.

    The response and manifest endpoint share this predicate so a client cannot
    turn a platform label, incomplete inventory, or inferred zero size into a
    download capability.
    """
    if rom.missing_from_fs:
        return None

    folder_components = [
        component
        for component in rom.components
        if component.kind is RomComponentKind.FOLDER
    ]
    if len(folder_components) != 1:
        return None

    folder_component = folder_components[0]
    members = folder_component.manifest_members
    total_size_bytes = sum(member.size_bytes for member in members)
    if (
        not members
        or any(
            member.missing_from_fs or member.size_bytes < 0 or len(member.sha256) != 64
            for member in members
        )
        or not meets_shared_download_threshold(total_size_bytes, len(members))
    ):
        return None

    if has_shared_download_single_file(rom):
        if (
            len(rom.files) != 1
            or folder_component.relative_path != "single-file-download"
            or len(members) != 1
            or members[0].relative_path
        ):
            return None
        simple_file = rom.files[0]
        if (
            simple_file.missing_from_fs
            or simple_file.file_size_bytes != rom.fs_size_bytes
            or members[0].size_bytes != simple_file.file_size_bytes
        ):
            return None
        return FolderDownloadCapabilitySchema(
            source_kind="file",
            member_count=1,
            total_size_bytes=total_size_bytes,
        )

    return FolderDownloadCapabilitySchema(
        source_kind="folder",
        member_count=len(members),
        total_size_bytes=total_size_bytes,
    )


def shared_download_preparation_capability(
    rom: Rom,
) -> FolderDownloadCapabilitySchema | None:
    """Project a legacy folder as preparable without treating it as verified.

    This intentionally consults persisted ROM facts only. Source traversal and
    component publication remain exclusive to the authorized manifest request.
    """
    if rom.missing_from_fs or rom.fs_size_bytes is None or rom.fs_size_bytes < 0:
        return None

    # A PS3 folder's member count is established only by the mapping-bound
    # manifest preparation. Permit that targeted verification for existing
    # small sources, so the same central threshold can admit a verified count
    # above twenty without guessing one from stale catalog state.
    if (
        rom.platform_slug != "ps3"
        and rom.fs_size_bytes < SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES
    ):
        return None
    if (
        rom.platform_slug == "ps3"
        and rom.fs_size_bytes < SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES
        and has_shared_download_single_file(rom)
    ):
        return None

    folder_components = [
        component
        for component in rom.components
        if component.kind is RomComponentKind.FOLDER
    ]
    if folder_components:
        return None

    return FolderDownloadCapabilitySchema(
        state="preparable",
        source_kind="file" if has_shared_download_single_file(rom) else "folder",
        member_count=0,
        total_size_bytes=rom.fs_size_bytes,
    )


def is_shared_download_eligible(rom: Rom) -> bool:
    """Answer whether verified persisted evidence authorizes whole-source delivery."""
    capability = shared_download_capability(rom)
    return capability is not None and capability.state == "ready"


def is_shared_download_preparable(rom: Rom) -> bool:
    """Answer whether a legacy folder may be verified at the POST boundary."""
    return shared_download_preparation_capability(rom) is not None


def prepare_folder_download_details(rom: Rom) -> None:
    """Project one canonical member inventory for a whole-folder download."""
    prepare_download_components(rom)
    capability = shared_download_capability(rom)
    rom.folder_download = capability or shared_download_preparation_capability(rom)  # type: ignore[assignment]
    if capability is not None and capability.state == "ready":
        # PC classification components describe the same source from a metadata
        # perspective. Native delivery exposes only the neutral inventory so
        # each original gets one selection and one transfer entry.
        rom.download_components = [  # type: ignore[assignment]
            component
            for component in rom.components
            if component.kind is RomComponentKind.FOLDER
        ]
