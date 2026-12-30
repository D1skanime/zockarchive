"""Resumable, evidence-backed identity conflict candidate projection."""

import hashlib
import json
from typing import TypedDict

from sqlalchemy import and_, or_, select, tuple_

from handler.database.base_handler import sync_session
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from models.base import utc_now
from models.metadata_catalog import (
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogIdentifier,
)
from models.metadata_catalog_identity_conflicts import (
    CatalogIdentityConflictBuild,
    CatalogIdentityConflictGroup,
    CatalogIdentityConflictMember,
)

BATCH_SIZE = 100


class Candidate(TypedDict):
    kind: str
    namespace: str
    platform_key: str | None
    provider_value: str | None
    catalog_id: str | None
    members: dict[str, tuple[str, str]]


def _key(*parts: object) -> str:
    payload = json.dumps(parts, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def process_identity_conflict_batch(generation_id: int) -> bool:
    """Project bounded identifier references without deciding candidate validity."""
    with sync_session.begin() as session:
        build = session.get(
            CatalogIdentityConflictBuild, generation_id, with_for_update=True
        )
        if build is None or build.state == "ready":
            return False
        generation = session.get(CatalogGeneration, generation_id)
        if generation is None or generation.state is not CatalogGenerationState.ACTIVE:
            build.state = "paused"
            return False
        build.state = "running"
        rows = session.execute(
            select(
                CatalogEntry.id,
                CatalogEntry.catalog_id,
                CatalogIdentifier.id,
                CatalogIdentifier.namespace,
                CatalogIdentifier.value,
                CatalogIdentifier.platform_key,
            )
            .join(CatalogIdentifier, CatalogIdentifier.entry_id == CatalogEntry.id)
            .where(
                CatalogEntry.generation_id == generation_id,
                CatalogEntry.state == CatalogEntryState.ACTIVE,
                or_(
                    CatalogEntry.id > build.entry_cursor,
                    and_(
                        CatalogEntry.id == build.entry_cursor,
                        CatalogIdentifier.id > build.identifier_cursor,
                    ),
                ),
            )
            .order_by(CatalogEntry.id, CatalogIdentifier.id)
            .limit(BATCH_SIZE)
        ).all()
        if not rows:
            build.state = "ready"
            return False
        candidates: dict[str, Candidate] = {}
        for _entry, catalog_id, _identifier, raw_namespace, value, platform in rows:
            namespace = canonical_provider(raw_namespace) or raw_namespace
            for kind, subject, member in (
                ("provider_collision", (namespace, value, platform), catalog_id),
                ("identity_multiplicity", (catalog_id, namespace, platform), value),
            ):
                group_key = _key(kind, *subject)
                group = candidates.setdefault(
                    group_key,
                    {
                        "kind": kind,
                        "namespace": namespace,
                        "platform_key": platform,
                        "provider_value": (
                            value if kind == "provider_collision" else None
                        ),
                        "catalog_id": (
                            catalog_id if kind == "identity_multiplicity" else None
                        ),
                        "members": {},
                    },
                )
                group["members"][_key(member)] = (catalog_id, value)
        groups = {
            group.group_key: group
            for group in session.scalars(
                select(CatalogIdentityConflictGroup).where(
                    CatalogIdentityConflictGroup.generation_id == generation_id,
                    CatalogIdentityConflictGroup.group_key.in_(candidates),
                )
            )
        }
        for key, candidate in candidates.items():
            if key not in groups:
                group = CatalogIdentityConflictGroup(
                    id=_key(generation_id, key),
                    generation_id=generation_id,
                    group_key=key,
                    kind=candidate["kind"],
                    namespace=candidate["namespace"],
                    platform_key=candidate["platform_key"],
                    provider_value=candidate["provider_value"],
                    catalog_id=candidate["catalog_id"],
                    member_count=0,
                    is_conflict=False,
                    revision=1,
                    review_status="unreviewed",
                )
                session.add(group)
                groups[key] = group
        session.flush()
        pairs = [
            (groups[key].id, member_key)
            for key, data in candidates.items()
            for member_key in data["members"]
        ]
        existing = set(
            session.execute(
                select(
                    CatalogIdentityConflictMember.group_id,
                    CatalogIdentityConflictMember.member_key,
                ).where(
                    tuple_(
                        CatalogIdentityConflictMember.group_id,
                        CatalogIdentityConflictMember.member_key,
                    ).in_(pairs)
                )
            ).all()
        )
        for key, candidate in candidates.items():
            group = groups[key]
            for member_key, (catalog_id, value) in candidate["members"].items():
                if (group.id, member_key) in existing:
                    continue
                session.add(
                    CatalogIdentityConflictMember(
                        group_id=group.id,
                        member_key=member_key,
                        catalog_id=catalog_id,
                        provider_value=value,
                    )
                )
                group.member_count += 1
                if group.member_count > 1 and not group.is_conflict:
                    group.is_conflict = True
                    group.detected_at = utc_now()
        build.entry_cursor = rows[-1][0]
        build.identifier_cursor = rows[-1][2]
        build.processed += len(rows)
        return True


def build_identity_conflicts(generation_id: int) -> None:
    """Run small transactions and retain progress for a later retry."""
    try:
        while process_identity_conflict_batch(generation_id):
            pass
    except Exception:
        with sync_session.begin() as session:
            build = session.get(
                CatalogIdentityConflictBuild, generation_id, with_for_update=True
            )
            if build is not None and build.state != "ready":
                build.state = "failed"
        raise
