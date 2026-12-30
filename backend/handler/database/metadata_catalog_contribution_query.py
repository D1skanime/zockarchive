"""Shared filtered relation for editorial contribution pages and selections."""

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import aliased

from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField
from models.metadata_catalog_provider_projection import CatalogContributionProvider
from models.platform import Platform
from models.rom import Rom, RomComponent


def contribution_query(*, namespace, field, locale, platform, provider, status, query):
    """Build the common filtered relation for pages and selection snapshots."""
    title = aliased(CatalogCurationField)
    clauses = [CatalogCurationDraft.namespace == namespace]
    if field:
        clauses.append(CatalogCurationField.field == field)
    if locale:
        clauses.append(CatalogCurationField.locale == locale)
    if status:
        clauses.append(CatalogCurationField.review_status == status)
    if platform:
        clauses.append(Platform.slug == platform)
    if provider:
        clauses.append(
            exists()
            .where(
                CatalogContributionProvider.field_id == CatalogCurationField.id,
                CatalogContributionProvider.provider == provider,
            )
            .correlate(CatalogCurationField)
        )
    if query:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        clauses.append(
            or_(
                title.value.ilike(f"%{escaped}%", escape="\\"),
                CatalogCurationDraft.catalog_id == query,
            )
        )
    return (
        select(
            CatalogCurationField,
            CatalogCurationDraft.catalog_id,
            CatalogCurationDraft.source_label,
            title.value,
            Platform.slug,
        )
        .join(
            CatalogCurationDraft,
            CatalogCurationDraft.id == CatalogCurationField.draft_id,
        )
        .outerjoin(
            title,
            and_(
                title.draft_id == CatalogCurationDraft.id,
                title.field == "title",
                title.locale == "",
            ),
        )
        .outerjoin(RomComponent, RomComponent.id == CatalogCurationDraft.component_id)
        .outerjoin(
            Rom,
            Rom.id == func.coalesce(CatalogCurationDraft.rom_id, RomComponent.rom_id),
        )
        .outerjoin(Platform, Platform.id == Rom.platform_id)
        .where(*clauses)
    )
