"""Bounded cursor pages of safe, indexed community evidence facts."""

import base64
import json
from datetime import UTC, datetime

from sqlalchemy import and_, or_, select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.evidence_index_keys import _safe
from handler.metadata_catalog.evidence_index_service import evidence_generation
from handler.metadata_catalog.package_schema import (
    format_utc_timestamp,
    parse_utc_timestamp,
)
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogEntry,
    CatalogRelease,
)
from models.metadata_catalog_evidence_editorial import (
    CatalogEvidenceGroup,
    CatalogEvidenceIndex,
    CatalogEvidenceIndexBuild,
    CatalogEvidenceReview,
)


def list_evidence(
    namespace: str,
    generation_id: int | None,
    filters: dict,
    sort: str,
    cursor: str | None,
    limit: int,
) -> dict:
    from handler.metadata_catalog.publication_base_evidence_guard import (
        withdrawal_index_complete,
    )

    with sync_session() as session:
        withdrawals_ready = withdrawal_index_complete(session)
        generation = evidence_generation(session, namespace, generation_id)
        release = session.get(CatalogRelease, generation.release_id)
        if release is None:
            raise LookupError("catalog_release_not_found")
        build = session.get(CatalogEvidenceIndexBuild, generation.id)
        if build is None or build.state != "ready":
            return {
                "generation_id": generation.id,
                "projection_version": generation.community_projection_version,
                "trust_level": release.trust_level.value,
                "state": build.state if build else "unavailable",
                "withdrawal_index_complete": withdrawals_ready,
                "unsupported_categories": ["naming_convention", "version_rule"],
                "as_of": None,
                "items": [],
                "next_cursor": None,
            }
        bound = [
            namespace,
            generation.id,
            generation.community_projection_version,
            filters,
            sort,
            limit,
        ]
        after = None
        as_of = format_utc_timestamp(datetime.now(UTC))
        if cursor:
            try:
                data = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")))
                if (
                    not isinstance(data, list)
                    or len(data) != 3
                    or data[0] != bound
                    or not isinstance(data[1], int)
                    or data[1] < 1
                ):
                    raise ValueError("invalid_cursor")
                as_of, after = data[2], data[1]
                parse_utc_timestamp(as_of)
            except (ValueError, TypeError, UnicodeError) as error:
                raise ValueError("invalid_or_stale_evidence_cursor") from error
        idx, ev, group, review = (
            CatalogEvidenceIndex,
            CatalogCommunityEvidence,
            CatalogEvidenceGroup,
            CatalogEvidenceReview,
        )
        clauses = [idx.generation_id == generation.id]
        if filters.get("evidence_id") is not None:
            clauses.append(idx.id == filters["evidence_id"])
        for name in (
            "catalog_id",
            "platform",
            "provider",
            "source_namespace",
            "language",
            "region",
            "evidence_state",
        ):
            if filters.get(name) is not None:
                clauses.append(getattr(idx, name) == filters[name])
        review_filter = filters.get("review_status")
        category_columns = {
            "provider_reference": idx.cat_provider,
            "alternative_title": idx.cat_alias,
            "region_context": idx.cat_region,
            "edition_context": idx.cat_edition,
            "unknown": idx.cat_unknown,
        }
        category = filters.get("category")
        if category:
            if category not in category_columns:
                raise ValueError("invalid_evidence_category")
            clauses.append(category_columns[category].is_(True))
        if review_filter == "unreviewed":
            clauses.append(review.evidence_id.is_(None))
        elif review_filter:
            clauses.append(review.status == review_filter)
        valid = and_(
            idx.validity_unknown.is_(False),
            or_(idx.valid_from.is_(None), idx.valid_from <= as_of),
            or_(idx.valid_until.is_(None), idx.valid_until > as_of),
        )
        validity = filters.get("validity")
        if validity == "valid":
            clauses.append(valid)
        elif validity == "invalid":
            clauses.append(and_(idx.validity_unknown.is_(False), ~valid))
        elif validity == "unknown":
            clauses.append(idx.validity_unknown.is_(True))
        if after is not None:
            clauses.append(idx.id > after if sort == "id_asc" else idx.id < after)
        statement = (
            select(idx, ev, group, review, CatalogEntry.title)
            .join(ev, ev.id == idx.id)
            .join(
                group,
                and_(
                    group.generation_id == idx.generation_id,
                    group.group_key == idx.group_key,
                ),
            )
            .outerjoin(review, review.evidence_id == idx.id)
            .outerjoin(
                CatalogEntry,
                and_(
                    CatalogEntry.generation_id == idx.generation_id,
                    CatalogEntry.catalog_id == idx.catalog_id,
                ),
            )
            .where(*clauses)
            .order_by(idx.id.asc() if sort == "id_asc" else idx.id.desc())
            .limit(limit + 1)
        )
        rows = session.execute(statement).all()
        more = len(rows) > limit
        rows = rows[:limit]
        items = []
        for item, evidence, aggregate, decision, catalog_title in rows:
            if item.validity_unknown:
                item_validity = "unknown"
            elif (item.valid_from and item.valid_from > as_of) or (
                item.valid_until and item.valid_until <= as_of
            ):
                item_validity = "invalid"
            else:
                item_validity = "valid"
            items.append(
                {
                    "id": item.id,
                    "evidence_key": evidence.evidence_key,
                    "catalog_id": item.catalog_id,
                    "catalog_title": _safe(catalog_title, 700),
                    "platform": item.platform,
                    "provider": item.provider,
                    "provider_id": _safe(evidence.provider_id, 255),
                    "source_namespace": item.source_namespace,
                    "source_release": item.source_release,
                    "review_reference_known": item.review_reference_known,
                    "language": item.language,
                    "region": item.region,
                    "categories": [
                        name
                        for name, column in category_columns.items()
                        if getattr(item, column.key)
                    ],
                    "state": item.evidence_state,
                    "valid_from": item.valid_from,
                    "valid_until": item.valid_until,
                    "validity": item_validity,
                    "evidence_revision": evidence.revision,
                    "review_status": decision.status if decision else "unreviewed",
                    "review_revision": decision.revision if decision else 0,
                    "recorded_independent_sources": (
                        aggregate.independent_count
                        if aggregate.unknown_count == 0
                        else None
                    ),
                    "unknown_source_records": aggregate.unknown_count,
                    "retracted_evidence_key": item.retracted_evidence_key,
                }
            )
        next_cursor = (
            base64.urlsafe_b64encode(
                json.dumps(
                    [bound, rows[-1][0].id, as_of], separators=(",", ":")
                ).encode()
            ).decode()
            if more
            else None
        )
        return {
            "generation_id": generation.id,
            "projection_version": generation.community_projection_version,
            "trust_level": release.trust_level.value,
            "state": "ready",
            "withdrawal_index_complete": withdrawals_ready,
            "unsupported_categories": ["naming_convention", "version_rule"],
            "as_of": as_of,
            "items": items,
            "next_cursor": next_cursor,
        }
