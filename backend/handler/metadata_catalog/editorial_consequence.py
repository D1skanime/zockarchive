"""Bounded facts for one conflict, without guessing downstream reach."""

from datetime import UTC, datetime

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata_catalog.editorial_conflict_membership import parse_conflict_keys
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogLinkState,
    CatalogLocalLink,
)
from models.metadata_catalog_editorial import CatalogContributionConflict
from models.metadata_catalog_identity_conflicts import CatalogIdentityConflictGroup


def local_link_exists_for(session, namespace: str, catalog_id: str) -> bool:
    return (
        session.scalar(
            select(CatalogLocalLink.id)
            .where(
                CatalogLocalLink.namespace == namespace,
                CatalogLocalLink.catalog_id == catalog_id,
                CatalogLocalLink.state == CatalogLinkState.ACCEPTED,
            )
            .limit(1)
        )
        is not None
    )


def conflict_facts(
    namespace: str, source_key: str, include_local: bool = False
) -> dict:
    """Return only the recorded relation and its revision, never private context."""
    parsed = parse_conflict_keys([source_key])
    with sync_session() as session:
        generation = _active_generation(session, namespace)
        if generation is None:
            raise LookupError("catalog_generation_not_found")
        catalog_id = None
        member_count = None
        comparison_generation_id = None
        if parsed["evidence"]:
            row = session.execute(
                select(
                    CatalogCommunityEvidence, CatalogCommunityIdentityLink.catalog_id
                )
                .join(
                    CatalogCommunityIdentityLink,
                    CatalogCommunityIdentityLink.id
                    == CatalogCommunityEvidence.identity_link_id,
                )
                .where(
                    CatalogCommunityEvidence.id == parsed["evidence"][0],
                    CatalogCommunityEvidence.generation_id == generation.id,
                    CatalogCommunityIdentityLink.generation_id == generation.id,
                    CatalogCommunityEvidence.state
                    == CatalogCommunityEvidenceState.CONFLICTED,
                )
            ).one_or_none()
            if row is None:
                raise LookupError("conflict_not_found")
            item, catalog_id = row
            revision = item.revision
            observed_at = item.updated_at
        elif parsed["identity"]:
            item = session.scalar(
                select(CatalogIdentityConflictGroup).where(
                    CatalogIdentityConflictGroup.id == parsed["identity"][0],
                    CatalogIdentityConflictGroup.generation_id == generation.id,
                    CatalogIdentityConflictGroup.is_conflict.is_(True),
                )
            )
            if item is None:
                raise LookupError("conflict_not_found")
            catalog_id = item.catalog_id
            revision = item.revision
            observed_at = item.updated_at
            member_count = item.member_count
        else:
            row = session.execute(
                select(
                    CatalogCurationField,
                    CatalogCurationDraft.catalog_id,
                    CatalogContributionConflict.base_generation_id,
                )
                .join(
                    CatalogCurationDraft,
                    CatalogCurationDraft.id == CatalogCurationField.draft_id,
                )
                .join(
                    CatalogContributionConflict,
                    CatalogContributionConflict.field_id == CatalogCurationField.id,
                )
                .where(
                    CatalogCurationField.id == parsed["contribution"][0],
                    CatalogCurationDraft.namespace == namespace,
                    CatalogContributionConflict.active.is_(True),
                )
            ).one_or_none()
            if row is None:
                raise LookupError("conflict_not_found")
            item, catalog_id, comparison_generation_id = row
            revision = item.revision
            observed_at = item.updated_at
        local_link_exists = None
        if catalog_id is not None and include_local:
            local_link_exists = local_link_exists_for(session, namespace, catalog_id)
        return {
            "source_key": source_key,
            "generation_id": generation.id,
            "projection_version": generation.community_projection_version,
            "revision": revision,
            "catalog_id": catalog_id,
            "recorded_member_count": member_count,
            "comparison_generation_id": comparison_generation_id,
            "possible_local_link": local_link_exists,
            "source_updated_at": observed_at,
            "calculated_at": datetime.now(UTC),
            "downstream_reach": "unknown",
        }
