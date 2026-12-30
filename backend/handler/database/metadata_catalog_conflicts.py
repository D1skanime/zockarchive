"""Bounded, evidence-backed catalog conflict projection."""

import base64
import json
from datetime import datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)


class MetadataCatalogConflicts:
    """Expose recorded community evidence conflicts without inventing reach."""

    @begin_session
    def list_catalog_conflicts(
        self,
        *,
        namespace: str,
        platform: str | None,
        provider: str | None,
        since: datetime | None,
        until: datetime | None,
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
            platform,
            provider,
            since.isoformat() if since else None,
            until.isoformat() if until else None,
            sort,
            limit,
        ]
        after_date, after_id = None, None
        if cursor:
            try:
                data = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")))
                if not isinstance(data, list) or len(data) != 5 or data[2] != filters:
                    raise ValueError("cursor_filter_changed")
                generation_id, version, _, date_text, after_id = data
                if (
                    generation is None
                    or generation.id != generation_id
                    or generation.community_projection_version != version
                ):
                    raise ValueError("catalog_generation_changed")
                if not isinstance(after_id, int) or after_id < 1:
                    raise ValueError("invalid_cursor")
                after_date = datetime.fromisoformat(date_text)
            except (UnicodeError, TypeError, ValueError) as error:
                raise ValueError("invalid_or_stale_conflict_cursor") from error
        if generation is None:
            return {"generation_id": None, "items": [], "next_cursor": None}
        evidence = CatalogCommunityEvidence
        clauses = [
            evidence.generation_id == generation.id,
            evidence.state == CatalogCommunityEvidenceState.CONFLICTED,
        ]
        if platform:
            clauses.append(evidence.platform_key == platform)
        if provider:
            clauses.append(evidence.provider_namespace == provider)
        if since:
            clauses.append(evidence.created_at >= since)
        if until:
            clauses.append(evidence.created_at < until)
        if after_date is not None:
            if sort == "oldest":
                clauses.append(
                    or_(
                        evidence.created_at > after_date,
                        and_(evidence.created_at == after_date, evidence.id > after_id),
                    )
                )
            else:
                clauses.append(
                    or_(
                        evidence.created_at < after_date,
                        and_(evidence.created_at == after_date, evidence.id < after_id),
                    )
                )
        ordering = (
            (evidence.created_at.asc(), evidence.id.asc())
            if sort == "oldest"
            else (evidence.created_at.desc(), evidence.id.desc())
        )
        rows = list(
            session.execute(
                select(evidence, CatalogCommunityIdentityLink.catalog_id)
                .join(
                    CatalogCommunityIdentityLink,
                    CatalogCommunityIdentityLink.id == evidence.identity_link_id,
                )
                .where(*clauses)
                .order_by(*ordering)
                .limit(limit + 1)
            )
        )
        more = len(rows) > limit
        rows = rows[:limit]
        next_cursor = None
        if more:
            last = rows[-1][0]
            next_cursor = base64.urlsafe_b64encode(
                json.dumps(
                    [
                        generation.id,
                        generation.community_projection_version,
                        filters,
                        last.created_at.isoformat(),
                        last.id,
                    ]
                ).encode("utf-8")
            ).decode("ascii")
        return {
            "generation_id": generation.id,
            "items": [
                {
                    "id": item.id,
                    "catalog_id": catalog_id,
                    "evidence_key": item.evidence_key,
                    "platform": item.platform_key,
                    "provider": item.provider_namespace,
                    "provider_id": item.provider_id,
                    "reason": item.conflict_reason,
                    "revision": item.revision,
                    "observed_at": item.created_at,
                    "risk": "unknown",
                }
                for item, catalog_id in rows
            ],
            "next_cursor": next_cursor,
        }
