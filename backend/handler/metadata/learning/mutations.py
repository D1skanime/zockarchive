"""Learning side effects for successful metadata persistence mutations."""

from hashlib import sha256
from typing import Any

from sqlalchemy.orm import Session

from models.rom import Rom

from .features import original_source_context
from .repository import MetadataLearningRepository

_METADATA_IDENTIFIER_FIELDS = (
    "igdb_id",
    "steam_id",
    "sgdb_id",
    "moby_id",
    "ss_id",
    "ra_id",
    "launchbox_id",
    "hasheous_id",
    "tgdb_id",
    "flashpoint_id",
    "hltb_id",
    "libretro_id",
)


def retract_explicit_unmatch(rom: Rom, data: dict[str, Any], session: Session) -> None:
    """Withdraw context evidence when the explicit unmatch mutation clears all IDs."""
    if not all(
        field in data and data[field] is None for field in _METADATA_IDENTIFIER_FIELDS
    ):
        return
    source_context = original_source_context(rom.fs_name, rom.fs_name_no_tags)
    MetadataLearningRepository().retract_context(
        platform_id=rom.platform_id,
        rom_id=rom.id,
        source_context=source_context,
        idempotency_key=sha256(
            f"unmatch:{rom.id}:{rom.updated_at.isoformat()}".encode()
        ).hexdigest(),
        session=session,
    )
