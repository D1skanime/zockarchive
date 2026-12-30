"""Create a publisher-bound job for one reviewed evidence withdrawal."""

import re
from uuid import UUID, uuid4

from sqlalchemy import select

from handler.auth.permissions import resolve_permissions
from handler.database.base_handler import sync_session
from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata.learning.review_selection_guard import permission_digest
from handler.metadata_catalog.editorial_namespace_revision import (
    lock_global_projection_revision,
    lock_namespace_revision,
)
from handler.metadata_catalog.editorial_selection_guard import EditorialSelectionChanged
from handler.metadata_catalog.publication_service import publication_response
from handler.metadata_catalog.publisher_authority import check_publisher_authority
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogRelease,
    CatalogTrustLevel,
)
from models.metadata_catalog_evidence_editorial import CatalogEvidenceReview
from models.metadata_catalog_publication import CatalogPublication
from models.metadata_catalog_selection import (
    CatalogEditorialSelection,
    CatalogEditorialSelectionItem,
)
from models.user import User

_RELEASE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,119}$")


def confirm_withdrawal_publication(
    actor_id: int,
    credential_id: int | None,
    namespace: str,
    evidence_id: int,
    generation_id: int,
    projection_version: int,
    evidence_revision: int,
    review_revision: int,
    evidence_key: str,
    release_id: str,
    base_public_confirmed: bool,
    idempotency_key: str,
) -> dict:
    try:
        identifier = str(UUID(idempotency_key))
    except ValueError as error:
        raise ValueError("invalid_publication_idempotency_key") from error
    if not base_public_confirmed or not _RELEASE.fullmatch(release_id):
        raise ValueError("publication_base_or_release_invalid")
    with sync_session.begin() as session:
        existing = session.get(CatalogPublication, identifier)
        if existing is not None:
            if (
                existing.actor_id != actor_id
                or existing.credential_id != credential_id
                or existing.kind != "evidence_withdrawal"
                or existing.namespace != namespace
                or existing.evidence_id != evidence_id
                or existing.generation_id != generation_id
                or existing.evidence_revision != evidence_revision
                or existing.evidence_review_revision != review_revision
                or existing.evidence_key != evidence_key
                or existing.release_id != release_id
            ):
                raise EditorialSelectionChanged("publication_idempotency_mismatch")
            selection = session.get(CatalogEditorialSelection, existing.selection_id)
            if selection is None:
                raise LookupError("selection_not_found")
            if selection.projection_version != projection_version:
                raise EditorialSelectionChanged("publication_idempotency_mismatch")
            check_publisher_authority(session, selection, check_generation=False)
            return publication_response(existing)
        actor = session.get(User, actor_id)
        generation = _active_generation(session, namespace, lock=True)
        if (
            actor is None
            or generation is None
            or generation.id != generation_id
            or generation.community_projection_version != projection_version
        ):
            raise EditorialSelectionChanged("evidence_generation_changed")
        evidence = session.scalar(
            select(CatalogCommunityEvidence)
            .where(
                CatalogCommunityEvidence.id == evidence_id,
                CatalogCommunityEvidence.generation_id == generation.id,
            )
            .with_for_update()
        )
        review = session.get(CatalogEvidenceReview, evidence_id, with_for_update=True)
        if (
            evidence is None
            or evidence.state != CatalogCommunityEvidenceState.ACTIVE
            or evidence.revision != evidence_revision
            or evidence.evidence_key != evidence_key
            or review is None
            or review.status != "withdrawal_requested"
            or review.revision != review_revision
        ):
            raise EditorialSelectionChanged("evidence_review_changed")
        release = session.get(CatalogRelease, generation.release_id)
        if release is None or release.trust_level is not CatalogTrustLevel.OFFICIAL:
            raise EditorialSelectionChanged("official_delta_requires_official_base")
        global_revision = lock_global_projection_revision(session)
        namespace_revision = lock_namespace_revision(session, namespace)
        from handler.metadata_catalog.publication_release_guard import (
            check_release_available,
        )

        check_release_available(
            session,
            namespace=namespace,
            release_id=release_id,
            generation_id=generation.id,
            projection_version=projection_version,
            global_projection_revision=global_revision,
            namespace_revision=namespace_revision,
        )
        selection = CatalogEditorialSelection(
            id=str(uuid4()),
            actor_id=actor_id,
            credential_id=credential_id,
            namespace=namespace,
            generation_id=generation.id,
            projection_version=projection_version,
            target="evidence",
            mode="explicit",
            filters={},
            permission_digest=permission_digest(
                resolve_permissions(actor, session=session)
            ),
            state="publishing",
            revision=1,
            selected_count=1,
            excluded_count=0,
            processed_count=1,
            preview_revision=1,
            preview_attempt=1,
            preview_action="withdrawal_preview",
            package_global_revision=global_revision,
            package_namespace_revision=namespace_revision,
            preview_counts={
                "eligible": 1,
                "excluded": 0,
                "field_changes": 1,
                "conflict_count": 0,
                "individual_review_count": 0,
                "samples": [],
                "package_facts": None,
            },
        )
        session.add(selection)
        session.flush()
        check_publisher_authority(session, selection, lock_generation=True)
        session.add(
            CatalogEditorialSelectionItem(
                selection_id=selection.id,
                source_id=evidence.id,
                expected_revision=evidence.revision,
                excluded=False,
                state="pending",
            )
        )
        job = CatalogPublication(
            id=identifier,
            actor_id=actor_id,
            credential_id=credential_id,
            selection_id=selection.id,
            selection_revision=1,
            preview_attempt=1,
            generation_id=generation.id,
            projection_version=projection_version,
            global_projection_revision=global_revision,
            namespace_revision=namespace_revision,
            namespace=namespace,
            base_manifest_digest=generation.manifest_digest,
            base_public_confirmed=True,
            release_id=release_id,
            release_sequence=release.release_sequence + 1,
            state="queued",
            kind="evidence_withdrawal",
            evidence_id=evidence.id,
            evidence_revision=evidence.revision,
            evidence_review_revision=review.revision,
            evidence_key=evidence.evidence_key,
            preview_counts=selection.preview_counts,
            processed=0,
            included=0,
        )
        session.add(job)
        session.flush()
        return publication_response(job)
