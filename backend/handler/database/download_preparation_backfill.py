"""Persist scanner classification for inventories created before download preparation."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from decorators.database import begin_session
from handler.filesystem.download_classification import classify_download_component
from models.rom import RomComponent


@begin_session
def backfill_download_preparation_classification(
    rom_id: int, session: Session = None  # type: ignore
) -> bool:
    """Apply the scanner's existing category rules to an already scanned manifest.

    Legacy inventories already contain stable paths, kinds and hashes. Reusing
    the scanner classifier restores their persisted projection without reading
    a source or replacing an operator-selected category.
    """
    components = session.scalars(
        select(RomComponent)
        .options(selectinload(RomComponent.manifest_members))
        .where(RomComponent.rom_id == rom_id)
    ).all()
    changed = False
    for component in components:
        before = (
            component.download_readiness,
            *(
                (member.detected_download_category, member.download_classification)
                for member in component.manifest_members
            ),
        )
        classify_download_component(component)
        after = (
            component.download_readiness,
            *(
                (member.detected_download_category, member.download_classification)
                for member in component.manifest_members
            ),
        )
        changed = changed or before != after
    return changed
