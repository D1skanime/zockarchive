"""Create and inspect actor-bound community editorial selections."""

from uuid import uuid4

from sqlalchemy import exists, select

from handler.auth.permissions import resolve_permissions
from handler.database.base_handler import sync_session
from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata.learning.review_selection_guard import permission_digest
from handler.metadata_catalog.editorial_selection_filters import selection_filters
from handler.metadata_catalog.editorial_selection_guard import (
    EditorialSelectionChanged,
    check_authority,
)
from handler.metadata_catalog.editorial_selection_limits import (
    MAX_ACTOR_CLEANUP_SELECTIONS,
    MAX_ACTOR_SELECTIONS,
)
from models.metadata_catalog_selection import CatalogEditorialSelection
from models.user import User


def selection_response(selection: CatalogEditorialSelection) -> dict:
    return {
        "id": selection.id,
        "namespace": selection.namespace,
        "target": selection.target,
        "mode": selection.mode,
        "filters": selection.filters,
        "generation_id": selection.generation_id,
        "revision": selection.revision,
        "state": selection.state,
        "selected_count": selection.selected_count - selection.excluded_count,
        "processed_count": selection.processed_count,
        "error_code": selection.error_code,
        "preview_revision": selection.preview_revision,
        "preview_attempt": selection.preview_attempt,
        "preview_action": selection.preview_action,
        "preview_counts": selection.preview_counts,
    }


def owned_selection(
    session,
    selection_id: str,
    actor_id: int,
    credential_id: int | None,
    *,
    lock: bool = True,
    check_generation: bool = True,
):
    stmt = select(CatalogEditorialSelection).where(
        CatalogEditorialSelection.id == selection_id,
        CatalogEditorialSelection.actor_id == actor_id,
    )
    if lock:
        stmt = stmt.with_for_update()
    selection = session.scalar(stmt)
    if selection is None or selection.credential_id != credential_id:
        raise LookupError("selection_not_found")
    check_authority(session, selection, check_generation=check_generation)
    return selection


def create_selection(
    actor_id: int,
    credential_id: int | None,
    namespace: str,
    target: str,
    mode: str,
    filters: dict,
) -> dict:
    normalized = selection_filters(target, filters)
    if mode not in {"filtered", "explicit"}:
        raise ValueError("invalid_selection_mode")
    with sync_session.begin() as session:
        actor = session.scalar(
            select(User).where(User.id == actor_id).with_for_update()
        )
        generation = _active_generation(session, namespace)
        if actor is None or generation is None:
            raise LookupError("selection_authority_or_generation_missing")
        perms = resolve_permissions(actor, session=session)
        selection = CatalogEditorialSelection(
            id=str(uuid4()),
            actor_id=actor_id,
            credential_id=credential_id,
            namespace=namespace,
            generation_id=generation.id,
            projection_version=generation.community_projection_version,
            target=target,
            mode=mode,
            filters=normalized,
            permission_digest=permission_digest(perms),
            state="building" if mode == "filtered" else "ready",
            revision=1,
            selected_count=0,
            excluded_count=0,
            processed_count=0,
            preview_attempt=0,
        )
        check_authority(session, selection)
        from models.metadata_catalog_editorial_job import CatalogEditorialJob
        from models.metadata_catalog_publication import CatalogPublication

        occupied = list(
            session.scalars(
                select(CatalogEditorialSelection.state)
                .where(
                    CatalogEditorialSelection.actor_id == actor_id,
                    CatalogEditorialSelection.state != "completed",
                    ~exists().where(
                        CatalogEditorialJob.selection_id == CatalogEditorialSelection.id
                    ),
                    ~exists().where(
                        CatalogPublication.selection_id == CatalogEditorialSelection.id
                    ),
                )
                .limit(MAX_ACTOR_SELECTIONS + MAX_ACTOR_CLEANUP_SELECTIONS)
            )
        )
        if (
            sum(state != "expired" for state in occupied) >= MAX_ACTOR_SELECTIONS
            or sum(state == "expired" for state in occupied)
            >= MAX_ACTOR_CLEANUP_SELECTIONS
        ):
            raise EditorialSelectionChanged("selection_quota_exceeded")
        session.add(selection)
        session.flush()
        return selection_response(selection)


def get_selection(actor_id: int, credential_id: int | None, selection_id: str) -> dict:
    with sync_session.begin() as session:
        selection = owned_selection(
            session, selection_id, actor_id, credential_id, lock=False
        )
        return selection_response(selection)


def retry_selection(
    actor_id: int, credential_id: int | None, selection_id: str
) -> dict:
    with sync_session.begin() as session:
        selection = owned_selection(session, selection_id, actor_id, credential_id)
        if selection.state != "failed" or selection.failed_stage not in {
            "building",
            "validating",
            "previewing",
        }:
            raise EditorialSelectionChanged("selection_not_retryable")
        selection.state = selection.failed_stage
        selection.failed_stage = None
        selection.error_code = None
        session.flush()
        return selection_response(selection)


def fail_selection_enqueue(selection_id: str) -> None:
    with sync_session.begin() as session:
        selection = session.scalar(
            select(CatalogEditorialSelection)
            .where(CatalogEditorialSelection.id == selection_id)
            .with_for_update()
        )
        if selection is not None and selection.state in {
            "building",
            "validating",
            "previewing",
        }:
            selection.failed_stage = selection.state
            selection.state = "failed"
            selection.error_code = "selection_queue_unavailable"


def delete_selection(
    actor_id: int, credential_id: int | None, selection_id: str
) -> None:
    from models.metadata_catalog_editorial_job import CatalogEditorialJob

    with sync_session.begin() as session:
        if session.get_bind().dialect.name != "sqlite":
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        selection = owned_selection(
            session, selection_id, actor_id, credential_id, check_generation=False
        )
        if selection.state not in {
            "ready",
            "building",
            "validating",
            "previewing",
            "failed",
            "stale",
            "expired",
        }:
            raise EditorialSelectionChanged("selection_execution_running")
        from models.metadata_catalog_publication import CatalogPublication

        if session.scalar(
            select(CatalogPublication.id)
            .where(CatalogPublication.selection_id == selection.id)
            .limit(1)
        ):
            raise EditorialSelectionChanged("selection_has_publication")
        if session.scalar(
            select(CatalogEditorialJob.id)
            .where(CatalogEditorialJob.selection_id == selection.id)
            .limit(1)
        ):
            raise EditorialSelectionChanged("selection_has_job_history")
        # Membership can contain hundreds of thousands of rows. Mark it for
        # bounded cleanup instead of cascading the entire selection in a request.
        selection.state = "expired"


def start_preview(
    actor_id: int,
    credential_id: int | None,
    selection_id: str,
    expected_revision: int,
    action: str,
) -> dict:
    with sync_session.begin() as session:
        selection = owned_selection(session, selection_id, actor_id, credential_id)
        if selection.revision != expected_revision:
            raise EditorialSelectionChanged("selection_changed")
        if (
            selection.state == "previewing"
            and selection.preview_revision == expected_revision
            and selection.preview_action == action
        ):
            return selection_response(selection)
        if (
            selection.state != "ready"
            or selection.selected_count <= selection.excluded_count
        ):
            raise EditorialSelectionChanged("selection_not_ready")
        if action not in {
            "reserve_review",
            "translation_assignment",
            "package_preview",
        }:
            raise ValueError("invalid_selection_action")
        if action == "package_preview" and selection.target != "contribution":
            raise ValueError("contribution_selection_required")
        if action == "translation_assignment" and (
            selection.target != "catalog"
            or not selection.filters.get("locale")
            or selection.filters.get("missing") is not True
        ):
            raise ValueError("translation_selection_required")
        if action == "package_preview":
            from handler.metadata_catalog.editorial_namespace_revision import (
                lock_global_projection_revision,
                lock_namespace_revision,
            )

            check_authority(session, selection, lock_generation=True)
            selection.package_global_revision = lock_global_projection_revision(session)
            selection.package_namespace_revision = lock_namespace_revision(
                session, selection.namespace
            )
        else:
            selection.package_global_revision = None
            selection.package_namespace_revision = None
        selection.state = "previewing"
        selection.preview_attempt += 1
        selection.preview_revision = selection.revision
        selection.preview_action = action
        selection.preview_counts = None
        selection.processed_count = 0
        session.flush()
        return selection_response(selection)
