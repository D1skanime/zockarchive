"""Server-owned eligibility for the shared large-game download flow."""

from collections import defaultdict
from typing import Literal

from pydantic import Field

from endpoints.responses.base import BaseModel
from handler.filesystem.download_manifest_evidence import source_version_binding
from handler.filesystem.folder_download import (
    SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES,
    has_shared_download_single_file,
)
from models.download_source_version import DownloadSourceVersionStatus
from models.rom import (
    DownloadCategory,
    DownloadMemberClassification,
    DownloadReadiness,
    Rom,
    RomComponentKind,
)


class FolderDownloadCapabilitySchema(BaseModel):
    """Safe aggregate for a shared-download source with recorded size evidence."""

    state: Literal["ready", "preparable"] = "ready"
    source_kind: Literal["file", "folder"]
    member_count: int = Field(ge=0)
    total_size_bytes: int = Field(ge=0)


class PreparedDownloadMemberSchema(BaseModel):
    """One persisted source member offered by the selection dialog.

    The browser can render this record without inspecting a library path. A
    member becomes selectable only after its scan-created source version is
    ready, while its structural limitation stays visible independently.
    """

    id: int = Field(ge=1)
    name: str
    size_bytes: int = Field(ge=0)
    category: DownloadCategory
    classification: DownloadMemberClassification
    preparation_state: Literal["preparing", "ready", "unavailable"]
    browser_readiness: DownloadReadiness
    default_selected: bool


class PreparedDownloadGroupSchema(BaseModel):
    """A non-empty category projection with immediately usable totals."""

    category: DownloadCategory
    member_count: int = Field(ge=1)
    total_size_bytes: int = Field(ge=0)
    selected_member_count: int = Field(ge=0)
    selected_size_bytes: int = Field(ge=0)
    members: list[PreparedDownloadMemberSchema]


class PreparedDownloadSelectionSchema(BaseModel):
    """Stored download selection facts, ordered for the approved dialog."""

    groups: list[PreparedDownloadGroupSchema]
    member_count: int = Field(ge=0)
    total_size_bytes: int = Field(ge=0)
    structure_bound_main_game: bool = False


_GROUP_ORDER = (
    DownloadCategory.MAIN_GAME,
    DownloadCategory.UPDATES_PATCHES,
    DownloadCategory.DLCS,
    DownloadCategory.EXPANSIONS,
    DownloadCategory.SOUNDTRACK,
    DownloadCategory.MANUAL,
    DownloadCategory.ARTBOOK_EXTRAS,
    DownloadCategory.UNASSIGNED,
)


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


def prepare_download_selection(rom: Rom) -> None:
    """Project scan-persisted members without opening or hashing their sources."""
    categorized: dict[DownloadCategory, list[PreparedDownloadMemberSchema]] = (
        defaultdict(list)
    )
    structure_bound_main_game = False
    for component in rom.components:
        if component.kind is RomComponentKind.FOLDER and any(
            candidate.kind is not RomComponentKind.FOLDER
            for candidate in rom.components
        ):
            # PC components classify the same source more precisely. The folder
            # inventory remains the compatibility path for non-PC sources only.
            continue
        for member in component.available_manifest_members:
            state = _member_preparation_state(member)
            category = member.download_category
            is_main_game = category is DownloadCategory.MAIN_GAME
            structure_bound_main_game = structure_bound_main_game or (
                is_main_game
                and component.download_readiness is DownloadReadiness.STRUCTURE_BOUND
            )
            categorized[category].append(
                PreparedDownloadMemberSchema(
                    id=member.id,
                    name=member.relative_path,
                    size_bytes=member.size_bytes,
                    category=category,
                    classification=member.download_classification,
                    preparation_state=state,
                    browser_readiness=component.download_readiness,
                    default_selected=is_main_game and state == "ready",
                )
            )

    groups = []
    for category in _GROUP_ORDER:
        members = sorted(categorized[category], key=lambda item: (item.name, item.id))
        if not members:
            continue
        selected = [member for member in members if member.default_selected]
        groups.append(
            PreparedDownloadGroupSchema(
                category=category,
                member_count=len(members),
                total_size_bytes=sum(member.size_bytes for member in members),
                selected_member_count=len(selected),
                selected_size_bytes=sum(member.size_bytes for member in selected),
                members=members,
            )
        )
    all_members = [member for group in groups for member in group.members]
    rom.download_selection = PreparedDownloadSelectionSchema(  # type: ignore[assignment]
        groups=groups,
        member_count=len(all_members),
        total_size_bytes=sum(member.size_bytes for member in all_members),
        structure_bound_main_game=structure_bound_main_game,
    )


def _member_preparation_state(member) -> Literal["preparing", "ready", "unavailable"]:
    """Read the current scanner binding without promoting stale evidence."""
    binding = source_version_binding(member)
    version = next(
        (
            candidate
            for candidate in member.source_versions
            if candidate.source_binding == binding
        ),
        None,
    )
    if version is None:
        return "preparing"
    if version.status is DownloadSourceVersionStatus.READY:
        return "ready"
    if version.status is DownloadSourceVersionStatus.FAILED:
        return "unavailable"
    return "preparing"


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

    This intentionally consults persisted ROM facts only. Manifest issuance
    refuses this compatibility state until the scan has published evidence.
    """
    if rom.missing_from_fs or rom.fs_size_bytes is None or rom.fs_size_bytes < 0:
        return None

    # A PS3 folder can require a small but structure-bound inventory. Keep its
    # pre-scan projection visible, but never infer verified member evidence.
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
    prepare_download_selection(rom)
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
