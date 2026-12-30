"""Page locally recorded withdrawal declarations for one evidence key."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.community_retractions import _is_semantic_retraction
from handler.metadata_catalog.evidence_index_keys import safe_release
from handler.metadata_catalog.evidence_index_service import evidence_generation
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)


def withdrawal_history(
    namespace: str, generation_id: int, evidence_id: int, after: int | None, limit: int
) -> dict:
    with sync_session() as session:
        generation = evidence_generation(session, namespace, generation_id)
        original = session.get(CatalogCommunityEvidence, evidence_id)
        if original is None or original.generation_id != generation.id:
            raise LookupError("evidence_not_found")
        statement = (
            select(
                CatalogCommunityEvidence,
                CatalogCommunityIdentityLink,
                CatalogGeneration,
                CatalogRelease,
            )
            .join(
                CatalogCommunityIdentityLink,
                CatalogCommunityIdentityLink.id
                == CatalogCommunityEvidence.identity_link_id,
            )
            .join(
                CatalogGeneration,
                CatalogGeneration.id == CatalogCommunityEvidence.generation_id,
            )
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .where(
                CatalogRelease.namespace == namespace,
                CatalogGeneration.state.in_(
                    (CatalogGenerationState.ACTIVE, CatalogGenerationState.RETIRED)
                ),
                CatalogCommunityEvidence.state
                == CatalogCommunityEvidenceState.TOMBSTONED,
                CatalogCommunityEvidence.retracted_evidence_key
                == original.evidence_key,
            )
        )
        if after is not None:
            statement = statement.where(CatalogCommunityEvidence.id > after)
        rows = session.execute(
            statement.order_by(CatalogCommunityEvidence.id).limit(limit + 1)
        ).all()
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "scope": "namespace_key_only",
            "items": [
                {
                    "id": evidence.id,
                    "generation_id": gen.id,
                    "generation_state": gen.state.value,
                    "release_id": safe_release(release.release_id),
                    "revision": evidence.revision,
                    "semantic_validated": identity.generation_id == gen.id
                    and _is_semantic_retraction(evidence, identity, namespace),
                    "recorded_at": evidence.created_at,
                }
                for evidence, identity, gen, release in rows
            ],
            "next_after": rows[-1][0].id if more else None,
        }
