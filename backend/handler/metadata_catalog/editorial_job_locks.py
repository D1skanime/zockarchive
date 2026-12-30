"""Lock mutable editorial filter dependencies in deterministic batches."""

from sqlalchemy import select

from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField
from models.platform import Platform
from models.rom import Rom, RomComponent


def _lock_targets(session, drafts):
    component_ids = sorted(
        {row.component_id for row in drafts if row.component_id is not None}
    )
    components = (
        session.execute(
            select(RomComponent.id, RomComponent.rom_id)
            .where(RomComponent.id.in_(component_ids))
            .order_by(RomComponent.id)
            .with_for_update()
        ).all()
        if component_ids
        else []
    )
    rom_ids = sorted(
        {row.rom_id for row in drafts if row.rom_id is not None}
        | {row.rom_id for row in components if row.rom_id is not None}
    )
    roms = (
        session.execute(
            select(Rom.id, Rom.platform_id)
            .where(Rom.id.in_(rom_ids))
            .order_by(Rom.id)
            .with_for_update()
        ).all()
        if rom_ids
        else []
    )
    platform_ids = sorted(
        {row.platform_id for row in roms if row.platform_id is not None}
    )
    if platform_ids:
        session.execute(
            select(Platform.id)
            .where(Platform.id.in_(platform_ids))
            .order_by(Platform.id)
            .with_for_update()
        ).all()


def lock_field_dependencies(session, ids):
    if not ids:
        return
    draft_ids = list(
        session.scalars(
            select(CatalogCurationField.draft_id).where(
                CatalogCurationField.id.in_(ids)
            )
        ).all()
    )
    drafts = (
        session.execute(
            select(
                CatalogCurationDraft.id,
                CatalogCurationDraft.rom_id,
                CatalogCurationDraft.component_id,
            )
            .where(CatalogCurationDraft.id.in_(draft_ids))
            .order_by(CatalogCurationDraft.id)
            .with_for_update()
        ).all()
        if draft_ids
        else []
    )
    session.execute(
        select(CatalogCurationField.id)
        .where(CatalogCurationField.id.in_(ids))
        .order_by(CatalogCurationField.id)
        .with_for_update()
    ).all()
    _lock_targets(session, drafts)


def lock_catalog_drafts(session, namespace, catalog_ids):
    if catalog_ids:
        session.execute(
            select(CatalogCurationDraft.id)
            .where(
                CatalogCurationDraft.namespace == namespace,
                CatalogCurationDraft.catalog_id.in_(catalog_ids),
            )
            .order_by(CatalogCurationDraft.id)
            .with_for_update()
        ).all()
