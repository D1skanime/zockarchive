"""Revision-bound editorial decisions separate from portable learning evidence."""

from datetime import UTC, datetime

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.evidence_index_service import evidence_generation
from handler.metadata_catalog.package_schema import format_utc_timestamp
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
)
from models.metadata_catalog_evidence_editorial import (
    CatalogEvidenceIndex,
    CatalogEvidenceIndexBuild,
    CatalogEvidenceReview,
    CatalogEvidenceReviewEvent,
)


def review_evidence(
    namespace: str,
    evidence_id: int,
    actor_id: int,
    expected_generation: int,
    expected_projection: int,
    expected_evidence_revision: int,
    expected_review_revision: int,
    status: str,
    reason: str,
) -> dict:
    if (
        status not in {"in_review", "approved", "rejected", "withdrawal_requested"}
        or not reason.strip()
        or len(reason) > 1000
    ):
        raise ValueError("invalid_evidence_review")
    with sync_session.begin() as session:
        generation = evidence_generation(session, namespace, None, lock=True)
        if (
            generation.id != expected_generation
            or generation.community_projection_version != expected_projection
        ):
            raise ValueError("evidence_generation_changed")
        evidence = session.scalar(
            select(CatalogCommunityEvidence)
            .where(
                CatalogCommunityEvidence.id == evidence_id,
                CatalogCommunityEvidence.generation_id == generation.id,
            )
            .with_for_update()
        )
        index = session.get(CatalogEvidenceIndex, evidence_id)
        build = session.get(CatalogEvidenceIndexBuild, generation.id)
        if (
            evidence is None
            or index is None
            or index.generation_id != generation.id
            or build is None
            or build.state != "ready"
        ):
            raise LookupError("evidence_not_found")
        if evidence.revision != expected_evidence_revision:
            raise ValueError("evidence_revision_changed")
        review = session.get(CatalogEvidenceReview, evidence_id, with_for_update=True)
        if (review.revision if review else 0) != expected_review_revision:
            raise ValueError("evidence_review_changed")
        if (
            status in {"approved", "withdrawal_requested"}
            and evidence.state != CatalogCommunityEvidenceState.ACTIVE
        ):
            raise ValueError("evidence_not_active")
        if status == "approved":
            now = format_utc_timestamp(datetime.now(UTC))
            if (
                index.independence_key is None
                or not index.review_reference_known
                or index.validity_unknown
                or (index.valid_from and index.valid_from > now)
                or (index.valid_until and index.valid_until <= now)
            ):
                raise ValueError("evidence_provenance_or_validity_unknown")
            retraction = session.scalar(
                select(CatalogEvidenceIndex.id)
                .where(
                    CatalogEvidenceIndex.generation_id == generation.id,
                    CatalogEvidenceIndex.evidence_state == "tombstoned",
                    CatalogEvidenceIndex.retracted_evidence_key
                    == evidence.evidence_key,
                )
                .limit(1)
            )
            if retraction is not None:
                raise ValueError("evidence_withdrawn_requires_review")
        revision = expected_review_revision + 1
        if review is None:
            review = CatalogEvidenceReview(
                evidence_id=evidence_id, revision=revision, status=status
            )
            session.add(review)
        else:
            review.revision = revision
            review.status = status
        session.add(
            CatalogEvidenceReviewEvent(
                evidence_id=evidence_id,
                actor_id=actor_id,
                revision=revision,
                status=status,
                reason=reason.strip(),
            )
        )
        from handler.metadata_catalog.editorial_namespace_revision import (
            bump_namespace_revision,
        )

        bump_namespace_revision(session, namespace)
        return {
            "evidence_id": evidence_id,
            "generation_id": generation.id,
            "evidence_revision": evidence.revision,
            "review_revision": revision,
            "status": status,
        }


def evidence_review_history(
    namespace: str, generation_id: int, evidence_id: int, after: int | None, limit: int
) -> dict:
    with sync_session() as session:
        generation = evidence_generation(session, namespace, generation_id)
        evidence = session.get(CatalogCommunityEvidence, evidence_id)
        if evidence is None or evidence.generation_id != generation.id:
            raise LookupError("evidence_not_found")
        statement = select(CatalogEvidenceReviewEvent).where(
            CatalogEvidenceReviewEvent.evidence_id == evidence_id
        )
        if after is not None:
            statement = statement.where(CatalogEvidenceReviewEvent.revision > after)
        rows = list(
            session.scalars(
                statement.order_by(CatalogEvidenceReviewEvent.revision).limit(limit + 1)
            )
        )
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "items": [
                {
                    "revision": item.revision,
                    "status": item.status,
                    "reason": item.reason,
                    "actor_id": item.actor_id,
                    "created_at": item.created_at,
                }
                for item in rows
            ],
            "next_after": rows[-1].revision if more else None,
        }
