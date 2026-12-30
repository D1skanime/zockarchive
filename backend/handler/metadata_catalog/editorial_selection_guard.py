"""Authority and generation checks for durable editorial selections."""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from config import (
    METADATA_CATALOG_CURATION_ENABLED,
    METADATA_CATALOG_CURATION_OWNER_USERNAME,
)
from handler.auth.permissions import resolve_permissions
from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata.learning.review_selection_guard import permission_digest
from models.client_token import ClientToken
from models.metadata_catalog_selection import CatalogEditorialSelection
from models.permission import PermAction, PermEntity
from models.user import User


class EditorialSelectionChanged(ValueError):
    """The selected authority, source generation or revisions changed."""


def check_live_authority(session: Session, actor_id: int, credential_id: int | None):
    """Resolve current actor and credential authority independently of a snapshot."""
    actor = session.get(User, actor_id)
    if not METADATA_CATALOG_CURATION_ENABLED or actor is None or not actor.enabled:
        raise EditorialSelectionChanged("selection_authority_changed")
    if (
        METADATA_CATALOG_CURATION_OWNER_USERNAME
        and actor.username != METADATA_CATALOG_CURATION_OWNER_USERNAME
    ):
        raise EditorialSelectionChanged("selection_authority_changed")
    perms = resolve_permissions(actor, session=session)
    if not all(
        perms.allows(PermEntity.USERS, action, owned=False)
        for action in (PermAction.READ, PermAction.WRITE)
    ):
        raise EditorialSelectionChanged("selection_authority_changed")
    if credential_id is not None:
        token = session.get(ClientToken, credential_id)
        if token is None or token.user_id != actor_id:
            raise EditorialSelectionChanged("selection_authority_changed")
        if not {"users.read", "users.write"}.issubset(set(token.scopes.split())):
            raise EditorialSelectionChanged("selection_authority_changed")
        if token.expires_at is not None:
            expiry = token.expires_at
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=UTC)
            if expiry <= datetime.now(UTC):
                raise EditorialSelectionChanged("selection_authority_changed")
    return perms


def check_authority(
    session: Session,
    selection: CatalogEditorialSelection,
    *,
    check_generation: bool = True,
    lock_generation: bool = False,
) -> None:
    perms = check_live_authority(session, selection.actor_id, selection.credential_id)
    if permission_digest(perms) != selection.permission_digest:
        raise EditorialSelectionChanged("selection_authority_changed")
    if check_generation:
        generation = _active_generation(
            session, selection.namespace, lock=lock_generation
        )
        if (
            generation is None
            or generation.id != selection.generation_id
            or generation.community_projection_version != selection.projection_version
        ):
            raise EditorialSelectionChanged("selection_generation_changed")
