"""Shared active-catalog filters for lists and explicit selections."""

from sqlalchemy import LargeBinary, and_, cast, exists, func, or_, select
from sqlalchemy.orm import Session

from handler.metadata_catalog.title_index_keys import normalize_title
from models.metadata_catalog import (
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
    CatalogEntryState,
    CatalogIdentifier,
    CatalogLocalizedText,
)
from models.metadata_catalog_search_index import (
    CatalogSearchTitle,
    CatalogTitleGram,
    CatalogTitleIndexBuild,
)


def catalog_conditions(
    namespace,
    generation_id,
    platform,
    platform_missing,
    provider,
    status,
    locale,
    missing,
):
    conditions = [
        CatalogEntry.generation_id == generation_id,
        CatalogEntry.state == CatalogEntryState.ACTIVE,
    ]
    if platform_missing:
        conditions.append(CatalogEntry.platform_key.is_(None))
    elif platform is not None:
        conditions.append(CatalogEntry.platform_key == platform)
    if status:
        conditions.append(
            exists(
                select(CatalogCurationField.id)
                .join(
                    CatalogCurationDraft,
                    CatalogCurationDraft.id == CatalogCurationField.draft_id,
                )
                .where(
                    CatalogCurationDraft.namespace == namespace,
                    CatalogCurationDraft.catalog_id == CatalogEntry.catalog_id,
                    CatalogCurationField.review_status == status,
                )
            )
        )
    if provider:
        conditions.append(
            exists()
            .where(
                and_(
                    CatalogIdentifier.entry_id == CatalogEntry.id,
                    CatalogIdentifier.namespace == provider,
                )
            )
            .correlate(CatalogEntry)
        )
    if locale and missing is not None:
        present = exists().where(
            and_(
                CatalogLocalizedText.entry_id == CatalogEntry.id,
                CatalogLocalizedText.field == "description",
                CatalogLocalizedText.locale == locale,
                func.trim(CatalogLocalizedText.value) != "",
            )
        )
        conditions.append(~present if missing else present)
    return conditions


def title_contains(session: Session, normalized: str):
    if session.get_bind().dialect.name in {"mysql", "mariadb"}:
        return (
            func.instr(
                cast(CatalogSearchTitle.normalized_title, LargeBinary),
                normalized.encode("utf-8"),
            )
            > 0
        )
    if session.get_bind().dialect.name == "postgresql":
        return func.strpos(CatalogSearchTitle.normalized_title, normalized) > 0
    return func.instr(CatalogSearchTitle.normalized_title, normalized) > 0


def catalog_query_condition(
    session: Session, generation_id: int, query: str, provider: str | None
):
    build = session.get(CatalogTitleIndexBuild, generation_id)
    if build is None or build.state != "ready":
        raise ValueError("catalog_title_index_not_ready")
    normalized = normalize_title(query)
    if not normalized:
        raise ValueError("catalog_query_empty_after_normalization")
    gram = normalized[:3].encode("utf-8")
    title = exists(
        select(CatalogTitleGram.entry_id)
        .join(
            CatalogSearchTitle, CatalogSearchTitle.entry_id == CatalogTitleGram.entry_id
        )
        .where(
            CatalogTitleGram.entry_id == CatalogEntry.id,
            CatalogTitleGram.generation_id == generation_id,
            CatalogTitleGram.gram == gram,
            title_contains(session, normalized),
        )
    ).correlate(CatalogEntry)
    conditions = [
        CatalogIdentifier.entry_id == CatalogEntry.id,
        CatalogIdentifier.value == query,
    ]
    if provider:
        conditions.append(CatalogIdentifier.namespace == provider)
    identifier = exists(select(CatalogIdentifier.id).where(*conditions)).correlate(
        CatalogEntry
    )
    return or_(title, identifier)
