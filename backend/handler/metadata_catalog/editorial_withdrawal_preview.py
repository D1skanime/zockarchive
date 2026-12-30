"""Read-only withdrawal facts for a reviewed active community evidence row."""

import re
from datetime import UTC, datetime

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata_catalog.editorial_consequence import local_link_exists_for
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
)

_KEY = re.compile(r"^[a-f0-9]{64}$")


def withdrawal_preview(
    namespace: str, evidence_key: str, include_local: bool = False
) -> dict:
    """Describe recorded facts without modifying evidence or local corrections."""
    if not _KEY.fullmatch(evidence_key):
        raise ValueError("invalid_evidence_key")
    with sync_session() as session:
        generation = _active_generation(session, namespace)
        if generation is None:
            raise LookupError("catalog_generation_not_found")
        row = session.execute(
            select(CatalogCommunityEvidence, CatalogCommunityIdentityLink.catalog_id)
            .join(
                CatalogCommunityIdentityLink,
                CatalogCommunityIdentityLink.id
                == CatalogCommunityEvidence.identity_link_id,
            )
            .where(
                CatalogCommunityEvidence.generation_id == generation.id,
                CatalogCommunityIdentityLink.generation_id == generation.id,
                CatalogCommunityEvidence.evidence_key == evidence_key,
                CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.ACTIVE,
            )
        ).one_or_none()
        if row is None:
            raise LookupError("active_evidence_not_found")
        evidence, catalog_id = row
        return {
            "evidence_key": evidence.evidence_key,
            "catalog_id": catalog_id,
            "generation_id": generation.id,
            "projection_version": generation.community_projection_version,
            "revision": evidence.revision,
            "possible_local_link": (
                local_link_exists_for(session, namespace, catalog_id)
                if include_local
                else None
            ),
            "current_projection_effect": "unknown",
            "immediate_change": "none",
            "recipient_change": "requires_package_activation",
            "downstream_reach": "unknown",
            "calculated_at": datetime.now(UTC),
        }
