"""Bounded read-only catalog searches for enabled editorial installations."""

import base64
import json

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.metadata_catalog.catalog_filter import catalog_conditions, title_contains
from handler.metadata_catalog.title_index_keys import normalize_title
from models.metadata_catalog import (
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogIdentifier,
    CatalogLocalizedText,
    CatalogRelease,
)
from models.metadata_catalog_search_index import (
    CatalogSearchTitle,
    CatalogTitleGram,
    CatalogTitleIndexBuild,
)


def _active_entry_id(
    session: Session, namespace: str, catalog_id: str, generation_id: int
) -> int:
    row = session.execute(
        select(CatalogEntry.id, CatalogGeneration.id)
        .join(CatalogGeneration, CatalogGeneration.id == CatalogEntry.generation_id)
        .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
        .where(
            CatalogRelease.namespace == namespace,
            CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            CatalogEntry.state == CatalogEntryState.ACTIVE,
            CatalogEntry.catalog_id == catalog_id,
        )
    ).first()
    if row is None:
        raise LookupError("catalog_entry_not_found")
    if row[1] != generation_id:
        raise ValueError("catalog_generation_changed")
    return row[0]


class MetadataCatalogSearch:
    """Read one namespace's active catalog without exposing local source paths."""

    @begin_session
    def search_catalog_entries(
        self,
        *,
        namespace: str,
        query: str | None,
        platform: str | None,
        platform_missing: bool,
        provider: str | None,
        contribution_status: str | None,
        locale: str | None,
        missing: bool | None,
        sort: str,
        cursor: str | None,
        limit: int,
        session: Session = None,
    ) -> dict:  # type: ignore
        generation = session.scalar(
            select(CatalogGeneration)
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .where(
                CatalogRelease.namespace == namespace,
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            )
        )
        filters = [
            namespace,
            query,
            platform,
            platform_missing,
            provider,
            contribution_status,
            locale,
            missing,
            sort,
            limit,
        ]
        after_id = 0
        if cursor:
            try:
                payload = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")))
                if not isinstance(payload, list) or len(payload) != 4:
                    raise ValueError("invalid_cursor")
                expected_generation, expected_projection, expected_filters, after_id = (
                    payload
                )
                if (
                    expected_filters != filters
                    or not isinstance(after_id, int)
                    or after_id < 0
                ):
                    raise ValueError("catalog_filter_changed")
                if (
                    generation is None
                    or expected_generation != generation.id
                    or expected_projection != generation.community_projection_version
                ):
                    raise ValueError("catalog_generation_changed")
            except (UnicodeError, TypeError, ValueError) as error:
                raise ValueError("invalid_or_stale_catalog_cursor") from error
        if generation is None:
            return {
                "generation_id": None,
                "projection_version": None,
                "items": [],
                "next_cursor": None,
            }
        conditions = catalog_conditions(
            namespace,
            generation.id,
            platform,
            platform_missing,
            provider,
            contribution_status,
            locale,
            missing,
        )
        if cursor:
            conditions.append(
                CatalogEntry.id < after_id
                if sort == "id_desc"
                else CatalogEntry.id > after_id
            )
        ordering = (
            CatalogEntry.id.desc() if sort == "id_desc" else CatalogEntry.id.asc()
        )
        base = select(CatalogEntry).where(*conditions)
        if query:
            build = session.get(CatalogTitleIndexBuild, generation.id)
            if build is None or build.state != "ready":
                raise ValueError("catalog_title_index_not_ready")
            normalized = normalize_title(query)
            if not normalized:
                raise ValueError("catalog_query_empty_after_normalization")
            gram = normalized[:3].encode("utf-8")
            contains = title_contains(session, normalized)
            titles = list(
                session.scalars(
                    base.join(
                        CatalogTitleGram,
                        and_(
                            CatalogTitleGram.entry_id == CatalogEntry.id,
                            CatalogTitleGram.generation_id == generation.id,
                            CatalogTitleGram.gram == gram,
                        ),
                    )
                    .join(
                        CatalogSearchTitle,
                        CatalogSearchTitle.entry_id == CatalogEntry.id,
                    )
                    .where(contains)
                    .order_by(ordering)
                    .limit(limit + 1)
                )
            )
            id_match = [CatalogIdentifier.value == query]
            if provider:
                id_match.append(CatalogIdentifier.namespace == provider)
            identifier_ids = list(
                session.scalars(
                    select(CatalogEntry.id)
                    .where(*conditions)
                    .join(
                        CatalogIdentifier, CatalogIdentifier.entry_id == CatalogEntry.id
                    )
                    .where(*id_match)
                    .distinct()
                    .order_by(ordering)
                    .limit(limit + 1)
                )
            )
            identifiers = (
                list(
                    session.scalars(
                        select(CatalogEntry).where(CatalogEntry.id.in_(identifier_ids))
                    )
                )
                if identifier_ids
                else []
            )
            matched = {item.id: item for item in (*titles, *identifiers)}
            rows = sorted(
                matched.values(), key=lambda item: item.id, reverse=sort == "id_desc"
            )[: limit + 1]
        else:
            rows = list(session.scalars(base.order_by(ordering).limit(limit + 1)))
        has_more = len(rows) > limit
        rows = rows[:limit]
        entry_ids = [row.id for row in rows]
        identifier_counts = {}
        description_counts = {}
        if entry_ids:
            identifier_counts = {
                entry_id: count
                for entry_id, count in session.execute(
                    select(CatalogIdentifier.entry_id, func.count(CatalogIdentifier.id))
                    .where(CatalogIdentifier.entry_id.in_(entry_ids))
                    .group_by(CatalogIdentifier.entry_id)
                )
            }
            description_counts = {
                entry_id: count
                for entry_id, count in session.execute(
                    select(
                        CatalogLocalizedText.entry_id,
                        func.count(CatalogLocalizedText.id),
                    )
                    .where(
                        CatalogLocalizedText.entry_id.in_(entry_ids),
                        CatalogLocalizedText.field == "description",
                        func.trim(CatalogLocalizedText.value) != "",
                    )
                    .group_by(CatalogLocalizedText.entry_id)
                )
            }
        return {
            "generation_id": generation.id,
            "projection_version": generation.community_projection_version,
            "items": [
                {
                    "catalog_id": row.catalog_id,
                    "revision": row.revision,
                    "title": row.title,
                    "platform": row.platform_key,
                    "identifier_count": identifier_counts.get(row.id, 0),
                    "description_count": description_counts.get(row.id, 0),
                }
                for row in rows
            ],
            "next_cursor": (
                base64.urlsafe_b64encode(
                    json.dumps(
                        [
                            generation.id,
                            generation.community_projection_version,
                            filters,
                            rows[-1].id,
                        ]
                    ).encode("utf-8")
                ).decode("ascii")
                if has_more
                else None
            ),
        }

    @begin_session
    def get_catalog_entry_detail(self, namespace: str, catalog_id: str, *, session: Session = None) -> dict:  # type: ignore
        """Return one active identity and its bounded provider references."""
        row = session.execute(
            select(CatalogEntry, CatalogGeneration, CatalogRelease)
            .join(CatalogGeneration, CatalogGeneration.id == CatalogEntry.generation_id)
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .where(
                CatalogRelease.namespace == namespace,
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
                CatalogEntry.state == CatalogEntryState.ACTIVE,
                CatalogEntry.catalog_id == catalog_id,
            )
        ).first()
        if row is None:
            raise LookupError("catalog_entry_not_found")
        entry, generation, release = row
        identifiers = list(
            session.scalars(
                select(CatalogIdentifier)
                .where(CatalogIdentifier.entry_id == entry.id)
                .order_by(CatalogIdentifier.id)
                .limit(65)
            )
        )
        return {
            "catalog_id": entry.catalog_id,
            "revision": entry.revision,
            "title": entry.title,
            "kind": entry.kind,
            "platform": entry.platform_key,
            "generation_id": generation.id,
            "projection_version": generation.community_projection_version,
            "source_label": release.source_label,
            "trust_level": release.trust_level.value,
            "identifiers": [
                {
                    "namespace": item.namespace,
                    "value": item.value,
                    "platform": item.platform_key,
                }
                for item in identifiers[:64]
            ],
            "identifiers_truncated": len(identifiers) > 64,
        }

    @begin_session
    def list_catalog_entry_texts(self, namespace: str, catalog_id: str, generation_id: int, after_id: int, limit: int, *, session: Session = None) -> dict:  # type: ignore
        """Page localized catalog text without returning a whole generation."""
        entry_id = _active_entry_id(session, namespace, catalog_id, generation_id)
        texts = list(
            session.scalars(
                select(CatalogLocalizedText)
                .where(
                    CatalogLocalizedText.entry_id == entry_id,
                    CatalogLocalizedText.id > after_id,
                )
                .order_by(CatalogLocalizedText.id)
                .limit(limit + 1)
            )
        )
        more = len(texts) > limit
        texts = texts[:limit]
        return {
            "generation_id": generation_id,
            "items": [
                {
                    "field": item.field,
                    "locale": item.locale,
                    "value": item.value,
                    "provenance": item.provenance,
                }
                for item in texts
            ],
            "next_after_id": texts[-1].id if more else None,
        }

    @begin_session
    def list_catalog_entry_identifiers(self, namespace: str, catalog_id: str, generation_id: int, after_id: int, limit: int, *, session: Session = None) -> dict:  # type: ignore
        """Page identifiers within the active generation without a full ID list."""
        entry_id = _active_entry_id(session, namespace, catalog_id, generation_id)
        items = list(
            session.scalars(
                select(CatalogIdentifier)
                .where(
                    CatalogIdentifier.entry_id == entry_id,
                    CatalogIdentifier.id > after_id,
                )
                .order_by(CatalogIdentifier.id)
                .limit(limit + 1)
            )
        )
        more = len(items) > limit
        items = items[:limit]
        return {
            "generation_id": generation_id,
            "items": [
                {
                    "namespace": item.namespace,
                    "value": item.value,
                    "platform": item.platform_key,
                }
                for item in items
            ],
            "next_after_id": items[-1].id if more else None,
        }
