"""Bounded candidate identity conflicts and explicit individual assessments."""

import base64
import json
from datetime import datetime
from typing import Any

from sqlalchemy import and_, or_, select, true
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.metadata_catalog import (
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)
from models.metadata_catalog_identity_conflicts import (
    CatalogIdentityConflictBuild,
    CatalogIdentityConflictDecision,
    CatalogIdentityConflictGroup,
    CatalogIdentityConflictMember,
)


def _active_generation(session: Session, namespace: str, *, lock: bool = False):
    statement = (
        select(CatalogGeneration)
        .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
        .where(
            CatalogRelease.namespace == namespace,
            CatalogGeneration.state == CatalogGenerationState.ACTIVE,
        )
    )
    if lock:
        statement = statement.with_for_update(of=CatalogGeneration)
    return session.scalar(statement)


def _group_item(group: CatalogIdentityConflictGroup) -> dict:
    return {
        "id": group.id,
        "kind": group.kind,
        "provider": group.namespace,
        "platform": group.platform_key,
        "provider_value": group.provider_value,
        "catalog_id": group.catalog_id,
        "member_count": group.member_count,
        "revision": group.revision,
        "review_status": group.review_status,
        "observed_at": group.detected_at,
        "risk": "unknown",
    }


class MetadataCatalogIdentityConflicts:
    """Report only evidence-backed candidates and preserve individual decisions."""

    @begin_session
    def get_identity_conflict_state(self, namespace: str, *, session: Session = None) -> dict:  # type: ignore
        generation = _active_generation(session, namespace)
        if generation is None:
            return {
                "generation_id": None,
                "state": "unavailable",
                "processed": 0,
                "updated_at": None,
            }
        build = session.get(CatalogIdentityConflictBuild, generation.id)
        return {
            "generation_id": generation.id,
            "state": build.state if build else "unavailable",
            "processed": build.processed if build else 0,
            "updated_at": build.updated_at if build else None,
        }

    @begin_session
    def prepare_identity_conflict_index(self, namespace: str, *, session: Session = None) -> tuple[int, str]:  # type: ignore
        generation = _active_generation(session, namespace, lock=True)
        if generation is None:
            raise LookupError("catalog_generation_not_found")
        build = session.get(
            CatalogIdentityConflictBuild, generation.id, with_for_update=True
        )
        if build is None:
            build = CatalogIdentityConflictBuild(
                generation_id=generation.id,
                state="queued",
                entry_cursor=0,
                identifier_cursor=0,
                processed=0,
            )
            session.add(build)
        elif build.state in {"failed", "paused"}:
            build.state = "queued"
        session.flush()
        return generation.id, build.state

    @begin_session
    def fail_identity_conflict_enqueue(self, generation_id: int, *, session: Session = None) -> None:  # type: ignore
        build = session.get(
            CatalogIdentityConflictBuild, generation_id, with_for_update=True
        )
        if build is not None and build.state == "queued":
            build.state = "failed"

    @begin_session
    def list_identity_conflicts(self, namespace: str, kind: str | None, provider: str | None, platform: str | None, status: str | None, sort: str, cursor: str | None, limit: int, since: datetime | None = None, until: datetime | None = None, *, session: Session = None) -> dict:  # type: ignore
        generation = _active_generation(session, namespace)
        if generation is None:
            if cursor:
                raise ValueError("invalid_or_stale_identity_cursor")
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
            status,
            sort,
            limit,
            since.isoformat() if since else None,
            until.isoformat() if until else None,
        ]
        after = None
        after_date = None
        if cursor:
            try:
                data = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")))
                if (
                    not isinstance(data, list)
                    or len(data) != 5
                    or data[:3]
                    != [generation.id, generation.community_projection_version, filters]
                    or not isinstance(data[3], str)
                    or len(data[3]) != 64
                ):
                    raise ValueError("invalid_cursor")
                after = data[3]
                if sort in {"oldest", "newest"}:
                    after_date = datetime.fromisoformat(data[4])
                elif data[4] is not None:
                    raise ValueError("invalid_cursor")
            except (UnicodeError, TypeError, ValueError) as error:
                raise ValueError("invalid_or_stale_identity_cursor") from error
        build = session.get(CatalogIdentityConflictBuild, generation.id)
        if build is None or build.state != "ready":
            return {
                "generation_id": generation.id,
                "state": build.state if build else "unavailable",
                "items": [],
                "next_cursor": None,
            }
        conditions = [
            CatalogIdentityConflictGroup.generation_id == generation.id,
            CatalogIdentityConflictGroup.is_conflict == true(),
        ]
        if kind:
            conditions.append(CatalogIdentityConflictGroup.kind == kind)
        if provider:
            conditions.append(CatalogIdentityConflictGroup.namespace == provider)
        if platform is not None:
            conditions.append(CatalogIdentityConflictGroup.platform_key == platform)
        if status:
            conditions.append(CatalogIdentityConflictGroup.review_status == status)
        if since:
            conditions.append(CatalogIdentityConflictGroup.detected_at >= since)
        if until:
            conditions.append(CatalogIdentityConflictGroup.detected_at < until)
        ordering: tuple[Any, ...]
        if sort in {"oldest", "newest"}:
            descending = sort == "newest"
            if after and after_date is not None:
                date_cmp = (
                    CatalogIdentityConflictGroup.detected_at < after_date
                    if descending
                    else CatalogIdentityConflictGroup.detected_at > after_date
                )
                id_cmp = (
                    CatalogIdentityConflictGroup.id < after
                    if descending
                    else CatalogIdentityConflictGroup.id > after
                )
                conditions.append(
                    or_(
                        date_cmp,
                        and_(
                            CatalogIdentityConflictGroup.detected_at == after_date,
                            id_cmp,
                        ),
                    )
                )
            ordering = (
                (
                    CatalogIdentityConflictGroup.detected_at.desc(),
                    CatalogIdentityConflictGroup.id.desc(),
                )
                if descending
                else (
                    CatalogIdentityConflictGroup.detected_at.asc(),
                    CatalogIdentityConflictGroup.id.asc(),
                )
            )
        else:
            if after:
                conditions.append(
                    CatalogIdentityConflictGroup.id < after
                    if sort == "id_desc"
                    else CatalogIdentityConflictGroup.id > after
                )
            ordering = (
                (
                    CatalogIdentityConflictGroup.id.desc()
                    if sort == "id_desc"
                    else CatalogIdentityConflictGroup.id.asc()
                ),
            )
        groups = list(
            session.scalars(
                select(CatalogIdentityConflictGroup)
                .where(*conditions)
                .order_by(*ordering)
                .limit(limit + 1)
            )
        )
        more = len(groups) > limit
        groups = groups[:limit]
        next_cursor = (
            base64.urlsafe_b64encode(
                json.dumps(
                    [
                        generation.id,
                        generation.community_projection_version,
                        filters,
                        groups[-1].id,
                        (
                            groups[-1].detected_at.isoformat()
                            if sort in {"oldest", "newest"} and groups[-1].detected_at
                            else None
                        ),
                    ]
                ).encode()
            ).decode()
            if more
            else None
        )
        return {
            "generation_id": generation.id,
            "state": "ready",
            "items": [_group_item(group) for group in groups],
            "next_cursor": next_cursor,
        }

    @begin_session
    def get_identity_conflict_members(self, namespace: str, group_id: str, after: str | None, limit: int, *, session: Session = None) -> dict:  # type: ignore
        generation = _active_generation(session, namespace)
        group = session.get(CatalogIdentityConflictGroup, group_id)
        if (
            generation is None
            or group is None
            or group.generation_id != generation.id
            or not group.is_conflict
        ):
            raise LookupError("identity_conflict_not_found")
        build = session.get(CatalogIdentityConflictBuild, generation.id)
        if build is None or build.state != "ready":
            raise ValueError("identity_conflict_index_not_ready")
        query = select(CatalogIdentityConflictMember).where(
            CatalogIdentityConflictMember.group_id == group_id
        )
        if after:
            query = query.where(CatalogIdentityConflictMember.member_key > after)
        rows = list(
            session.scalars(
                query.order_by(CatalogIdentityConflictMember.member_key).limit(
                    limit + 1
                )
            )
        )
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "group": _group_item(group),
            "generation_id": generation.id,
            "items": [
                {"catalog_id": row.catalog_id, "provider_value": row.provider_value}
                for row in rows
            ],
            "next_after": rows[-1].member_key if more else None,
        }

    @begin_session
    def review_identity_conflict(self, namespace: str, group_id: str, expected_revision: int, outcome: str, rationale: str, actor_id: int, *, session: Session = None) -> dict:  # type: ignore
        generation = _active_generation(session, namespace, lock=True)
        group = session.get(
            CatalogIdentityConflictGroup, group_id, with_for_update=True
        )
        if (
            generation is None
            or group is None
            or group.generation_id != generation.id
            or not group.is_conflict
        ):
            raise LookupError("identity_conflict_not_found")
        build = session.get(CatalogIdentityConflictBuild, generation.id)
        if (
            build is None
            or build.state != "ready"
            or group.revision != expected_revision
        ):
            raise ValueError("identity_conflict_changed")
        if outcome not in {"confirmed", "not_conflict"} or not rationale.strip():
            raise ValueError("invalid_identity_assessment")
        group.revision += 1
        group.review_status = outcome
        session.add(
            CatalogIdentityConflictDecision(
                group_id=group.id,
                actor_id=actor_id,
                revision=group.revision,
                outcome=outcome,
                rationale=rationale.strip(),
            )
        )
        session.flush()
        from handler.metadata_catalog.editorial_namespace_revision import (
            bump_namespace_revision,
        )

        bump_namespace_revision(session, namespace)
        return _group_item(group)

    @begin_session
    def list_identity_conflict_decisions(
        self,
        namespace: str,
        group_id: str,
        after_revision: int,
        limit: int,
        *,
        session: Session = None
    ) -> dict:  # type: ignore
        """Page explicit assessments without exposing private source contexts."""
        generation = _active_generation(session, namespace)
        group = session.get(CatalogIdentityConflictGroup, group_id)
        if (
            generation is None
            or group is None
            or group.generation_id != generation.id
            or not group.is_conflict
        ):
            raise LookupError("identity_conflict_not_found")
        decisions = list(
            session.scalars(
                select(CatalogIdentityConflictDecision)
                .where(
                    CatalogIdentityConflictDecision.group_id == group_id,
                    CatalogIdentityConflictDecision.revision > after_revision,
                )
                .order_by(CatalogIdentityConflictDecision.revision)
                .limit(limit + 1)
            )
        )
        more = len(decisions) > limit
        decisions = decisions[:limit]
        return {
            "items": [
                {
                    "revision": item.revision,
                    "actor_id": item.actor_id,
                    "outcome": item.outcome,
                    "rationale": item.rationale,
                    "created_at": item.created_at,
                }
                for item in decisions
            ],
            "next_after_revision": decisions[-1].revision if more else None,
        }
