"""Create and inspect an owner-authorized immutable package preparation job."""

import re
from uuid import uuid4

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.editorial_namespace_revision import (
    lock_global_projection_revision,
    lock_namespace_revision,
)
from handler.metadata_catalog.editorial_selection import owned_selection
from handler.metadata_catalog.editorial_selection_guard import EditorialSelectionChanged
from handler.metadata_catalog.publisher_authority import check_publisher_authority
from models.metadata_catalog import (
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
    CatalogTrustLevel,
)
from models.metadata_catalog_publication import CatalogPublication
from models.metadata_catalog_selection import CatalogEditorialSelection

_RELEASE_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,119}$")


def publication_response(job: CatalogPublication) -> dict:
    return {
        key: getattr(job, key)
        for key in (
            "id",
            "selection_id",
            "selection_revision",
            "preview_attempt",
            "generation_id",
            "projection_version",
            "namespace",
            "base_manifest_digest",
            "release_id",
            "release_sequence",
            "state",
            "kind",
            "evidence_id",
            "evidence_revision",
            "evidence_review_revision",
            "evidence_key",
            "processed",
            "included",
            "error_code",
            "created_at",
        )
    }


def confirm_publication(
    actor_id: int,
    credential_id: int | None,
    selection_id: str,
    revision: int,
    attempt: int,
    release_id: str,
    base_public_confirmed: bool,
    package_mode: str = "delta",
) -> dict:
    """Bind a publisher decision to a completed, unchanged candidate selection."""
    if package_mode not in {"delta", "snapshot"}:
        raise ValueError("invalid_publication_mode")
    if not base_public_confirmed:
        raise ValueError("publication_base_context_not_confirmed")
    if not _RELEASE_ID.fullmatch(release_id):
        raise ValueError("invalid_publication_release_id")
    with sync_session.begin() as session:
        selection = owned_selection(
            session, selection_id, actor_id, credential_id, check_generation=False
        )
        check_publisher_authority(session, selection, lock_generation=True)
        existing = session.scalar(
            select(CatalogPublication).where(
                CatalogPublication.selection_id == selection.id,
                CatalogPublication.preview_attempt == attempt,
            )
        )
        if existing is not None:
            if (
                existing.selection_revision != revision
                or existing.release_id != release_id
                or existing.kind != f"contribution_{package_mode}"
            ):
                raise EditorialSelectionChanged("publication_preview_changed")
            return publication_response(existing)
        facts = (selection.preview_counts or {}).get("package_facts")
        if (
            selection.target != "contribution"
            or selection.state != "ready"
            or selection.revision != revision
            or selection.preview_revision != revision
            or selection.preview_attempt != attempt
            or selection.preview_action != "package_preview"
            or not isinstance(facts, dict)
        ):
            raise EditorialSelectionChanged("publication_preview_changed")
        if facts.get("unknown", 0):
            raise EditorialSelectionChanged("publication_requires_individual_review")
        if facts.get("added", 0) + facts.get("changed", 0) < 1:
            raise EditorialSelectionChanged("publication_no_changes")
        generation = session.get(CatalogGeneration, selection.generation_id)
        if generation is None or generation.state != CatalogGenerationState.ACTIVE:
            raise EditorialSelectionChanged("selection_generation_changed")
        if (
            lock_global_projection_revision(session)
            != selection.package_global_revision
        ):
            raise EditorialSelectionChanged("selection_sources_changed")
        if (
            lock_namespace_revision(session, selection.namespace)
            != selection.package_namespace_revision
        ):
            raise EditorialSelectionChanged("selection_sources_changed")
        release = session.get(CatalogRelease, generation.release_id)
        if release is None or release.namespace != selection.namespace:
            raise EditorialSelectionChanged("selection_generation_changed")
        if (
            package_mode == "delta"
            and release.trust_level is not CatalogTrustLevel.OFFICIAL
        ):
            raise EditorialSelectionChanged("official_delta_requires_official_base")
        if package_mode == "snapshot":
            from handler.metadata_catalog.package import ENTRY_MAX_COUNT
            from models.metadata_catalog import CatalogCommunityEvidence

            if generation.entry_count > ENTRY_MAX_COUNT:
                raise EditorialSelectionChanged("snapshot_entry_limit_exceeded")
            if (
                release.trust_level is not CatalogTrustLevel.OFFICIAL
                and session.scalar(
                    select(CatalogCommunityEvidence.id)
                    .where(CatalogCommunityEvidence.generation_id == generation.id)
                    .limit(1)
                )
                is not None
            ):
                raise EditorialSelectionChanged(
                    "snapshot_local_evidence_requires_review"
                )
        from handler.metadata_catalog.publication_release_guard import (
            check_release_available,
        )

        check_release_available(
            session,
            namespace=selection.namespace,
            release_id=release_id,
            generation_id=generation.id,
            projection_version=selection.projection_version,
            global_projection_revision=selection.package_global_revision,
            namespace_revision=selection.package_namespace_revision,
        )
        job = CatalogPublication(
            id=str(uuid4()),
            actor_id=actor_id,
            credential_id=credential_id,
            selection_id=selection.id,
            selection_revision=revision,
            preview_attempt=attempt,
            generation_id=generation.id,
            projection_version=selection.projection_version,
            global_projection_revision=selection.package_global_revision,
            namespace_revision=selection.package_namespace_revision,
            namespace=selection.namespace,
            base_manifest_digest=generation.manifest_digest,
            base_public_confirmed=True,
            release_id=release_id,
            release_sequence=release.release_sequence + 1,
            state="queued",
            kind=f"contribution_{package_mode}",
            preview_counts=dict(selection.preview_counts),
            processed=0,
            included=0,
        )
        selection.state = "publishing"
        session.add(job)
        session.flush()
        return publication_response(job)


def owned_publication(
    session,
    actor_id: int,
    credential_id: int | None,
    publication_id: str,
    *,
    lock: bool = False,
    check_generation: bool = False,
):
    statement = select(CatalogPublication).where(
        CatalogPublication.id == publication_id, CatalogPublication.actor_id == actor_id
    )
    if lock:
        statement = statement.with_for_update()
    job = session.scalar(statement)
    if job is None or job.credential_id != credential_id:
        raise LookupError("publication_not_found")
    selection = owned_selection(
        session,
        job.selection_id,
        actor_id,
        credential_id,
        lock=lock,
        check_generation=False,
    )
    check_publisher_authority(session, selection, check_generation=check_generation)
    return job, selection


def get_publication(
    actor_id: int, credential_id: int | None, publication_id: str
) -> dict:
    with sync_session.begin() as session:
        job, _ = owned_publication(session, actor_id, credential_id, publication_id)
        from handler.metadata_catalog.publication_visibility import (
            publication_status_overrides,
        )

        result = publication_response(job)
        reason = publication_status_overrides(session, job.namespace, [job]).get(job.id)
        if reason:
            result.update(state="stale", error_code=reason)
        return result


def publication_changes(
    actor_id: int,
    credential_id: int | None,
    publication_id: str,
    after: int,
    limit: int,
    outcome: str | None,
    field_name: str | None,
    locale: str | None,
    platform: str | None,
) -> dict:
    from models.metadata_catalog_publication import CatalogPublicationChange

    with sync_session.begin() as session:
        job, _ = owned_publication(session, actor_id, credential_id, publication_id)
        if job.state != "ready_unsigned":
            raise EditorialSelectionChanged("publication_not_ready")
        query = select(CatalogPublicationChange).where(
            CatalogPublicationChange.publication_id == job.id,
            CatalogPublicationChange.field_id > after,
        )
        if outcome:
            query = query.where(CatalogPublicationChange.outcome == outcome)
        if field_name:
            query = query.where(CatalogPublicationChange.field_name == field_name)
        if locale:
            query = query.where(CatalogPublicationChange.locale == locale)
        if platform:
            query = query.where(CatalogPublicationChange.platform == platform)
        rows = list(
            session.scalars(
                query.order_by(CatalogPublicationChange.field_id).limit(limit + 1)
            )
        )
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "items": [
                {
                    key: getattr(row, key)
                    for key in (
                        "field_id",
                        "field_revision",
                        "catalog_id",
                        "field_name",
                        "locale",
                        "platform",
                        "outcome",
                        "valid_until",
                        "old_value",
                        "proposed_value",
                    )
                }
                for row in rows
            ],
            "next_after": rows[-1].field_id if more else None,
        }


def publication_shards(
    actor_id: int,
    credential_id: int | None,
    publication_id: str,
    after: int,
    limit: int,
) -> dict:
    from models.metadata_catalog_publication import CatalogPublicationShard

    with sync_session.begin() as session:
        job, _ = owned_publication(session, actor_id, credential_id, publication_id)
        if job.state != "ready_unsigned":
            raise EditorialSelectionChanged("publication_not_ready")
        rows = session.execute(
            select(
                CatalogPublicationShard.ordinal,
                CatalogPublicationShard.name,
                CatalogPublicationShard.size_bytes,
                CatalogPublicationShard.digest,
                CatalogPublicationShard.entry_count,
            )
            .where(
                CatalogPublicationShard.publication_id == job.id,
                CatalogPublicationShard.ordinal > after,
            )
            .order_by(CatalogPublicationShard.ordinal)
            .limit(limit + 1)
        ).all()
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "items": [
                {
                    "ordinal": ordinal,
                    "name": name,
                    "size_bytes": size,
                    "digest": digest,
                    "entry_count": count,
                }
                for ordinal, name, size, digest, count in rows
            ],
            "next_after": rows[-1][0] if more else None,
        }


def publication_artifact(
    actor_id: int, credential_id: int | None, publication_id: str, ordinal: int | None
) -> tuple[str, bytes]:
    from models.metadata_catalog_publication import CatalogPublicationShard

    with sync_session.begin() as session:
        job, selection = owned_publication(
            session,
            actor_id,
            credential_id,
            publication_id,
            lock=True,
            check_generation=True,
        )
        check_publisher_authority(session, selection, lock_generation=True)
        if lock_global_projection_revision(session) != job.global_projection_revision:
            raise EditorialSelectionChanged("selection_sources_changed")
        if lock_namespace_revision(session, job.namespace) != job.namespace_revision:
            raise EditorialSelectionChanged("selection_sources_changed")
        if job.state != "ready_unsigned" or job.manifest is None:
            raise EditorialSelectionChanged("publication_not_ready")
        from datetime import UTC, datetime

        from sqlalchemy import func

        from handler.metadata_catalog.package import format_utc_timestamp
        from models.metadata_catalog_publication import CatalogPublicationChange

        valid_until = session.scalar(
            select(func.min(CatalogPublicationChange.valid_until)).where(
                CatalogPublicationChange.publication_id == job.id
            )
        )
        if valid_until is not None and valid_until <= format_utc_timestamp(
            datetime.now(UTC)
        ):
            raise EditorialSelectionChanged("publication_evidence_expired")
        if ordinal is None:
            return "manifest.json", job.manifest.encode("utf-8")
        shard = session.get(CatalogPublicationShard, (job.id, ordinal))
        if shard is None:
            raise LookupError("publication_shard_not_found")
        return shard.name, shard.content


def fail_publication_enqueue(publication_id: str) -> None:
    with sync_session.begin() as session:
        job = session.scalar(
            select(CatalogPublication)
            .where(CatalogPublication.id == publication_id)
            .with_for_update()
        )
        if job is not None and job.state == "queued":
            selection = session.get(
                CatalogEditorialSelection, job.selection_id, with_for_update=True
            )
            job.state = "failed"
            job.error_code = "publication_queue_unavailable"
            if selection is not None and selection.state == "publishing":
                selection.state = "ready"


def retry_publication(
    actor_id: int, credential_id: int | None, publication_id: str
) -> dict:
    with sync_session.begin() as session:
        job, selection = owned_publication(
            session, actor_id, credential_id, publication_id, lock=True
        )
        resumable = (job.state == "failed" and selection.state == "ready") or (
            job.state in {"queued", "validating", "running"}
            and selection.state == "publishing"
        )
        if (
            not resumable
            or selection.revision != job.selection_revision
            or selection.preview_attempt != job.preview_attempt
        ):
            raise EditorialSelectionChanged("publication_not_retryable")
        check_publisher_authority(session, selection, lock_generation=True)
        if lock_global_projection_revision(session) != job.global_projection_revision:
            raise EditorialSelectionChanged("selection_sources_changed")
        if (
            lock_namespace_revision(session, selection.namespace)
            != job.namespace_revision
        ):
            raise EditorialSelectionChanged("selection_sources_changed")
        from handler.metadata_catalog.publication_release_guard import (
            check_release_available,
        )

        check_release_available(
            session,
            namespace=job.namespace,
            release_id=job.release_id,
            generation_id=job.generation_id,
            projection_version=job.projection_version,
            global_projection_revision=job.global_projection_revision,
            namespace_revision=job.namespace_revision,
            current_id=job.id,
        )
        selection.state = "publishing"
        job.state = "queued"
        job.lease_token = None
        job.error_code = None
        return publication_response(job)
