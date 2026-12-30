"""The explicit publisher boundary for package preparation."""

from sqlalchemy.orm import Session

from config import (
    METADATA_CATALOG_CURATION_ENABLED,
    METADATA_CATALOG_CURATION_OWNER_USERNAME,
)
from handler.metadata_catalog.editorial_selection_guard import (
    EditorialSelectionChanged,
    check_authority,
)
from models.metadata_catalog_selection import CatalogEditorialSelection
from models.user import Role, User


def check_publisher_authority(
    session: Session,
    selection: CatalogEditorialSelection,
    *,
    lock_generation: bool = False,
    check_generation: bool = True,
) -> None:
    """Require configured owner and admin on top of selection and credential checks."""
    check_authority(
        session,
        selection,
        lock_generation=lock_generation,
        check_generation=check_generation,
    )
    actor = session.get(User, selection.actor_id)
    if (
        not METADATA_CATALOG_CURATION_ENABLED
        or not METADATA_CATALOG_CURATION_OWNER_USERNAME
        or actor is None
        or not actor.enabled
        or actor.role != Role.ADMIN
        or actor.username != METADATA_CATALOG_CURATION_OWNER_USERNAME
    ):
        raise EditorialSelectionChanged("publisher_authority_required")
