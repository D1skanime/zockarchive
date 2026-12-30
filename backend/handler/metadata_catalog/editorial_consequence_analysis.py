"""Bounded asynchronous analysis of possible local identity dependencies."""

from datetime import UTC, datetime

from sqlalchemy import func, select

from handler.database.base_handler import sync_session
from handler.database.metadata_catalog_identity_conflicts import _active_generation
from models.intelligence_review import IntelligenceReviewCase
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityIdentityLink,
    CatalogLinkState,
    CatalogLocalLink,
)
from models.metadata_catalog_identity_conflicts import (
    CatalogIdentityConflictBuild,
    CatalogIdentityConflictGroup,
    CatalogIdentityConflictMember,
)
from models.rom import RomComponent

BATCH_SIZE = 100


def group_snapshot(session, namespace: str, group_id: str):
    generation = _active_generation(session, namespace)
    if generation is None:
        raise LookupError("catalog_generation_not_found")
    group = session.get(CatalogIdentityConflictGroup, group_id)
    build = session.get(CatalogIdentityConflictBuild, generation.id)
    if (
        group is None
        or group.generation_id != generation.id
        or not group.is_conflict
        or build is None
        or build.state != "ready"
    ):
        raise LookupError("identity_conflict_not_ready")
    return generation, group


def analysis_target(namespace: str, group_id: str) -> tuple[int, int, int]:
    with sync_session() as session:
        generation, group = group_snapshot(session, namespace, group_id)
        return generation.id, generation.community_projection_version, group.revision


def analyze_group(
    namespace: str, group_id: str, expected: tuple[int, int, int]
) -> dict:
    """Count possible accepted local links in a consistent, paged snapshot."""
    started = datetime.now(UTC)
    total_identities = total_links = total_evidence = 0
    possible_scan_case = False
    cursor = ""
    with sync_session() as session:
        if session.get_bind().dialect.name in {"mysql", "mariadb", "postgresql"}:
            session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        generation, group = group_snapshot(session, namespace, group_id)
        if (
            generation.id,
            generation.community_projection_version,
            group.revision,
        ) != tuple(expected):
            return {"state": "stale"}
        while True:
            identities = list(
                session.scalars(
                    select(CatalogIdentityConflictMember.catalog_id)
                    .where(
                        CatalogIdentityConflictMember.group_id == group_id,
                        CatalogIdentityConflictMember.catalog_id > cursor,
                    )
                    .distinct()
                    .order_by(CatalogIdentityConflictMember.catalog_id)
                    .limit(BATCH_SIZE)
                )
            )
            if not identities:
                break
            total_identities += len(identities)
            total_links += (
                session.scalar(
                    select(func.count(CatalogLocalLink.id)).where(
                        CatalogLocalLink.namespace == namespace,
                        CatalogLocalLink.catalog_id.in_(identities),
                        CatalogLocalLink.state == CatalogLinkState.ACCEPTED,
                    )
                )
                or 0
            )
            total_evidence += (
                session.scalar(
                    select(func.count(CatalogCommunityEvidence.id))
                    .join(
                        CatalogCommunityIdentityLink,
                        CatalogCommunityIdentityLink.id
                        == CatalogCommunityEvidence.identity_link_id,
                    )
                    .where(
                        CatalogCommunityIdentityLink.generation_id == generation.id,
                        CatalogCommunityIdentityLink.catalog_id.in_(identities),
                        CatalogCommunityEvidence.generation_id == generation.id,
                    )
                )
                or 0
            )
            if not possible_scan_case:
                possible_scan_case = (
                    session.scalar(
                        select(IntelligenceReviewCase.id)
                        .select_from(CatalogLocalLink)
                        .outerjoin(
                            RomComponent,
                            RomComponent.id == CatalogLocalLink.component_id,
                        )
                        .join(
                            IntelligenceReviewCase,
                            IntelligenceReviewCase.rom_id
                            == func.coalesce(
                                CatalogLocalLink.rom_id, RomComponent.rom_id
                            ),
                        )
                        .where(
                            CatalogLocalLink.namespace == namespace,
                            CatalogLocalLink.catalog_id.in_(identities),
                            CatalogLocalLink.state == CatalogLinkState.ACCEPTED,
                        )
                        .limit(1)
                    )
                    is not None
                )
            cursor = identities[-1]
    try:
        current = analysis_target(namespace, group_id)
    except LookupError:
        return {"state": "stale"}
    if current != tuple(expected):
        return {"state": "stale"}
    return {
        "state": "ready",
        "group_id": group_id,
        "generation_id": expected[0],
        "projection_version": expected[1],
        "revision": expected[2],
        "identities": total_identities,
        "possible_local_links": total_links,
        "recorded_catalog_evidence": total_evidence,
        "possible_scan_case": possible_scan_case,
        "downstream_reach": "unknown",
        "snapshot_started_at": started.isoformat(),
        "calculated_at": datetime.now(UTC).isoformat(),
    }
