"""Merge bounded evidence and identity conflict pages in a stable order."""

import base64
import json
from datetime import datetime

from sqlalchemy import and_, exists, false, func, or_, select, true
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata_catalog.provider_namespaces import (
    catalog_provider_namespaces_for_search,
)
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogCurationDraft,
    CatalogCurationField,
)
from models.metadata_catalog_editorial import CatalogContributionConflict
from models.metadata_catalog_identity_conflicts import (
    CatalogIdentityConflictBuild,
    CatalogIdentityConflictGroup,
)
from models.metadata_catalog_provider_projection import (
    CatalogContributionProvider,
    CatalogContributionProviderBuild,
)
from models.platform import Platform
from models.rom import Rom, RomComponent


def _after_conditions(
    column, identifier, source, after_time, after_source, after_id, descending
):
    date_cmp = column < after_time if descending else column > after_time
    source_before = source < after_source if descending else source > after_source
    tie = []
    if source_before:
        tie.append(column == after_time)
    elif source == after_source:
        id_cmp = identifier < after_id if descending else identifier > after_id
        tie.append(and_(column == after_time, id_cmp))
    return or_(date_cmp, *tie)


_PRIORITY = {"identity": 3, "evidence": 2, "contribution": 1}


def _apply_cursor(
    clauses,
    source,
    timestamp,
    identifier,
    after_time,
    after_source,
    after_id,
    descending,
    sort,
):
    if after_time is None:
        return
    if sort == "priority":
        if _PRIORITY[source] > _PRIORITY[after_source]:
            clauses.append(false())
            return
        if _PRIORITY[source] < _PRIORITY[after_source]:
            return
    clauses.append(
        _after_conditions(
            timestamp,
            identifier,
            source,
            after_time,
            after_source,
            after_id,
            descending,
        )
    )


class MetadataCatalogConflictOverview:
    """Page the complete available conflict inventory without fetching its IDs."""

    @begin_session
    def list_conflict_overview(self, namespace: str, kind: str | None, provider: str | None, platform: str | None, platform_missing: bool, status: str | None, since: datetime | None, until: datetime | None, sort: str, cursor: str | None, limit: int, *, risk: str | None = None, source_ids: dict | None = None, session: Session = None) -> dict:  # type: ignore
        generation = _active_generation(session, namespace)
        if generation is None:
            if cursor:
                raise ValueError("invalid_or_stale_conflict_cursor")
            return {
                "generation_id": None,
                "state": "unavailable",
                "items": [],
                "next_cursor": None,
            }
        filters = [
            namespace,
            kind,
            provider,
            platform,
            platform_missing,
            status,
            since.isoformat() if since else None,
            until.isoformat() if until else None,
            sort,
            limit,
            risk,
        ]
        after_time = after_source = after_id = None
        if cursor:
            try:
                data = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")))
                if (
                    not isinstance(data, list)
                    or len(data) != 6
                    or data[:3]
                    != [generation.id, generation.community_projection_version, filters]
                ):
                    raise ValueError("invalid_cursor")
                after_time = datetime.fromisoformat(data[3])
                after_source, after_id = data[4], data[5]
                if (
                    after_source not in {"evidence", "identity", "contribution"}
                    or (
                        after_source in {"evidence", "contribution"}
                        and (not isinstance(after_id, int) or after_id < 1)
                    )
                    or (
                        after_source == "identity"
                        and (not isinstance(after_id, str) or len(after_id) != 64)
                    )
                ):
                    raise ValueError("invalid_cursor")
            except (UnicodeError, TypeError, ValueError) as error:
                raise ValueError("invalid_or_stale_conflict_cursor") from error
        include_evidence = (
            kind in (None, "evidence")
            and status in (None, "unknown")
            and not platform_missing
            and risk != "potential"
        )
        include_identity = kind in (
            None,
            "provider_collision",
            "identity_multiplicity",
        ) and status in (None, "unreviewed", "confirmed", "not_conflict")
        include_contribution = kind in (None, "description") and status in (
            None,
            "conflicted",
        )
        if include_identity:
            build = session.get(CatalogIdentityConflictBuild, generation.id)
            if build is None or build.state != "ready":
                return {
                    "generation_id": generation.id,
                    "state": build.state if build else "unavailable",
                    "items": [],
                    "next_cursor": None,
                }
        if include_contribution and provider:
            build = session.get(CatalogContributionProviderBuild, namespace)
            if build is None or build.state != "ready":
                return {
                    "generation_id": generation.id,
                    "state": "contribution_provider_index_unavailable",
                    "items": [],
                    "next_cursor": None,
                }
        descending = sort in {"newest", "priority"}
        combined = []
        if include_evidence:
            evidence = CatalogCommunityEvidence
            clauses = [
                evidence.generation_id == generation.id,
                evidence.state == CatalogCommunityEvidenceState.CONFLICTED,
            ]
            if source_ids is not None:
                clauses.append(evidence.id.in_(source_ids.get("evidence", [])))
            if provider:
                try:
                    providers = catalog_provider_namespaces_for_search(provider)
                except ValueError:
                    providers = (provider,)
                clauses.append(evidence.provider_namespace.in_(providers))
            if platform is not None:
                clauses.append(evidence.platform_key == platform)
            if since:
                clauses.append(evidence.created_at >= since)
            if until:
                clauses.append(evidence.created_at < until)
            _apply_cursor(
                clauses,
                "evidence",
                evidence.created_at,
                evidence.id,
                after_time,
                after_source,
                after_id,
                descending,
                sort,
            )
            ordering = (
                (evidence.created_at.desc(), evidence.id.desc())
                if descending
                else (evidence.created_at.asc(), evidence.id.asc())
            )
            rows = session.execute(
                select(evidence, CatalogCommunityIdentityLink.catalog_id)
                .join(
                    CatalogCommunityIdentityLink,
                    CatalogCommunityIdentityLink.id == evidence.identity_link_id,
                )
                .where(*clauses)
                .order_by(*ordering)
                .limit(limit + 1)
            ).all()
            for item, catalog_id in rows:
                combined.append(
                    (
                        item.created_at,
                        "evidence",
                        item.id,
                        {
                            "source": "evidence",
                            "id": str(item.id),
                            "kind": "evidence",
                            "catalog_id": catalog_id,
                            "provider": item.provider_namespace,
                            "platform": item.platform_key,
                            "provider_value": item.provider_id,
                            "member_count": None,
                            "revision": item.revision,
                            "review_status": "unknown",
                            "observed_at": item.created_at,
                            "risk": "unknown",
                            "risk_basis": "unverified_effect",
                            "priority": _PRIORITY["evidence"],
                            "reason": item.conflict_reason,
                            "base_generation_id": generation.id,
                        },
                    )
                )
        if include_identity:
            group = CatalogIdentityConflictGroup
            clauses = [
                group.generation_id == generation.id,
                group.is_conflict == true(),
            ]
            if source_ids is not None:
                clauses.append(group.id.in_(source_ids.get("identity", [])))
            if kind:
                clauses.append(group.kind == kind)
            if provider:
                clauses.append(group.namespace == provider)
            if platform_missing:
                clauses.append(group.platform_key.is_(None))
            elif platform is not None:
                clauses.append(group.platform_key == platform)
            if status:
                clauses.append(group.review_status == status)
            if risk == "potential":
                clauses.append(group.review_status == "confirmed")
            elif risk == "unknown":
                clauses.append(group.review_status != "confirmed")
            if since:
                clauses.append(group.detected_at >= since)
            if until:
                clauses.append(group.detected_at < until)
            _apply_cursor(
                clauses,
                "identity",
                group.detected_at,
                group.id,
                after_time,
                after_source,
                after_id,
                descending,
                sort,
            )
            ordering = (
                (group.detected_at.desc(), group.id.desc())
                if descending
                else (group.detected_at.asc(), group.id.asc())
            )
            rows = session.scalars(
                select(group).where(*clauses).order_by(*ordering).limit(limit + 1)
            ).all()
            for item in rows:
                if item.detected_at is None:
                    raise ValueError("identity_conflict_detection_time_missing")
                combined.append(
                    (
                        item.detected_at,
                        "identity",
                        item.id,
                        {
                            "source": "identity",
                            "id": item.id,
                            "kind": item.kind,
                            "catalog_id": item.catalog_id,
                            "provider": item.namespace,
                            "platform": item.platform_key,
                            "provider_value": item.provider_value,
                            "member_count": item.member_count,
                            "revision": item.revision,
                            "review_status": item.review_status,
                            "observed_at": item.detected_at,
                            "risk": (
                                "potential"
                                if item.review_status == "confirmed"
                                else "unknown"
                            ),
                            "risk_basis": (
                                "confirmed_identity"
                                if item.review_status == "confirmed"
                                else "unverified_effect"
                            ),
                            "priority": _PRIORITY["identity"],
                            "reason": None,
                            "base_generation_id": generation.id,
                        },
                    )
                )
        if include_contribution:
            conflict = CatalogContributionConflict
            field = CatalogCurationField
            draft = CatalogCurationDraft
            clauses = [conflict.active == true(), draft.namespace == namespace]
            if source_ids is not None:
                clauses.append(
                    conflict.field_id.in_(source_ids.get("contribution", []))
                )
            if risk == "potential":
                clauses.append(conflict.base_generation_id == generation.id)
            elif risk == "unknown":
                clauses.append(
                    or_(
                        conflict.base_generation_id.is_(None),
                        conflict.base_generation_id != generation.id,
                    )
                )
            if provider:
                clauses.append(
                    exists()
                    .where(
                        CatalogContributionProvider.field_id == field.id,
                        CatalogContributionProvider.provider == provider,
                    )
                    .correlate(field)
                )
            if platform_missing:
                clauses.append(Platform.slug.is_(None))
            elif platform is not None:
                clauses.append(Platform.slug == platform)
            if since:
                clauses.append(conflict.detected_at >= since)
            if until:
                clauses.append(conflict.detected_at < until)
            _apply_cursor(
                clauses,
                "contribution",
                conflict.detected_at,
                conflict.field_id,
                after_time,
                after_source,
                after_id,
                descending,
                sort,
            )
            ordering = (
                (conflict.detected_at.desc(), conflict.field_id.desc())
                if descending
                else (conflict.detected_at.asc(), conflict.field_id.asc())
            )
            rows = session.execute(
                select(conflict, field, draft.catalog_id, Platform.slug)
                .join(field, field.id == conflict.field_id)
                .join(draft, draft.id == field.draft_id)
                .outerjoin(RomComponent, RomComponent.id == draft.component_id)
                .outerjoin(
                    Rom, Rom.id == func.coalesce(draft.rom_id, RomComponent.rom_id)
                )
                .outerjoin(Platform, Platform.id == Rom.platform_id)
                .where(*clauses)
                .order_by(*ordering)
                .limit(limit + 1)
            ).all()
            for item, contribution, catalog_id, platform_slug in rows:
                combined.append(
                    (
                        item.detected_at,
                        "contribution",
                        item.field_id,
                        {
                            "source": "contribution",
                            "id": str(item.field_id),
                            "kind": "description",
                            "catalog_id": catalog_id,
                            "provider": None,
                            "platform": platform_slug,
                            "provider_value": None,
                            "member_count": None,
                            "revision": contribution.revision,
                            "review_status": contribution.review_status,
                            "observed_at": item.detected_at,
                            "risk": (
                                "potential"
                                if item.base_generation_id == generation.id
                                else "unknown"
                            ),
                            "risk_basis": (
                                "recorded_description_current_base"
                                if item.base_generation_id == generation.id
                                else "unverified_effect"
                            ),
                            "priority": _PRIORITY["contribution"],
                            "reason": item.reason,
                            "base_generation_id": item.base_generation_id,
                        },
                    )
                )
        combined.sort(
            key=lambda item: (
                (_PRIORITY[item[1]] if sort == "priority" else 0),
                item[0],
                item[1],
                item[2],
            ),
            reverse=descending,
        )
        more = len(combined) > limit
        combined = combined[:limit]
        next_cursor = (
            base64.urlsafe_b64encode(
                json.dumps(
                    [
                        generation.id,
                        generation.community_projection_version,
                        filters,
                        combined[-1][0].isoformat(),
                        combined[-1][1],
                        combined[-1][2],
                    ]
                ).encode()
            ).decode()
            if more
            else None
        )
        return {
            "generation_id": generation.id,
            "state": "ready",
            "items": [item[3] for item in combined],
            "next_cursor": next_cursor,
        }
