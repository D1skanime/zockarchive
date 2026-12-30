"""Resumable bounded indexing and deduplication of imported evidence."""

from sqlalchemy import select, tuple_

from handler.database.base_handler import sync_session
from handler.metadata_catalog.evidence_index_keys import project_evidence
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogGeneration,
    CatalogGenerationState,
)
from models.metadata_catalog_evidence_editorial import (
    CatalogEvidenceGroup,
    CatalogEvidenceIndependentSource,
    CatalogEvidenceIndex,
    CatalogEvidenceIndexBuild,
)

BATCH_SIZE = 100


def process_evidence_index_batch(generation_id: int) -> bool:
    with sync_session.begin() as session:
        build = session.get(
            CatalogEvidenceIndexBuild, generation_id, with_for_update=True
        )
        if build is None or build.state == "ready":
            return False
        generation = session.get(CatalogGeneration, generation_id)
        if generation is None or generation.state not in {
            CatalogGenerationState.ACTIVE,
            CatalogGenerationState.RETIRED,
        }:
            build.state = "paused"
            return False
        build.state = "running"
        rows = session.execute(
            select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
            .outerjoin(
                CatalogCommunityIdentityLink,
                CatalogCommunityIdentityLink.id
                == CatalogCommunityEvidence.identity_link_id,
            )
            .where(
                CatalogCommunityEvidence.generation_id == generation_id,
                CatalogCommunityEvidence.id > build.cursor_id,
            )
            .order_by(CatalogCommunityEvidence.id)
            .limit(BATCH_SIZE)
        ).all()
        if not rows:
            build.state = "ready"
            from handler.metadata_catalog.editorial_namespace_revision import (
                bump_global_projection_revision,
            )

            bump_global_projection_revision(session)
            return False
        if any(
            identity is None or identity.generation_id != generation_id
            for _, identity in rows
        ):
            raise ValueError("evidence_identity_generation_mismatch")
        projected = [
            (evidence, project_evidence(evidence, identity))
            for evidence, identity in rows
        ]
        group_keys = {item["group_key"] for _, item in projected}
        groups = {
            g.group_key: g
            for g in session.scalars(
                select(CatalogEvidenceGroup).where(
                    CatalogEvidenceGroup.generation_id == generation_id,
                    CatalogEvidenceGroup.group_key.in_(group_keys),
                )
            )
        }
        for key in group_keys:
            if key not in groups:
                groups[key] = CatalogEvidenceGroup(
                    generation_id=generation_id,
                    group_key=key,
                    independent_count=0,
                    unknown_count=0,
                )
                session.add(groups[key])
        pairs = {
            (item["group_key"], item["independence_key"])
            for evidence, item in projected
            if evidence.state == CatalogCommunityEvidenceState.ACTIVE
            and item["independence_key"] is not None
        }
        known = (
            set(
                session.execute(
                    select(
                        CatalogEvidenceIndependentSource.group_key,
                        CatalogEvidenceIndependentSource.independence_key,
                    ).where(
                        CatalogEvidenceIndependentSource.generation_id == generation_id,
                        tuple_(
                            CatalogEvidenceIndependentSource.group_key,
                            CatalogEvidenceIndependentSource.independence_key,
                        ).in_(pairs),
                    )
                ).all()
            )
            if pairs
            else set()
        )
        for evidence, item in projected:
            session.add(CatalogEvidenceIndex(**item))
            if evidence.state == CatalogCommunityEvidenceState.ACTIVE:
                group = groups[item["group_key"]]
                pair = (item["group_key"], item["independence_key"])
                if pair[1] is None:
                    group.unknown_count += 1
                elif pair not in known:
                    session.add(
                        CatalogEvidenceIndependentSource(
                            generation_id=generation_id,
                            group_key=pair[0],
                            independence_key=pair[1],
                        )
                    )
                    known.add(pair)
                    group.independent_count += 1
        build.cursor_id = rows[-1][0].id
        build.processed += len(rows)
        return True


def build_evidence_index(generation_id: int) -> None:
    try:
        while process_evidence_index_batch(generation_id):
            pass
    except Exception:
        with sync_session.begin() as session:
            build = session.get(
                CatalogEvidenceIndexBuild, generation_id, with_for_update=True
            )
            if build is not None and build.state != "ready":
                build.state = "failed"
        raise
