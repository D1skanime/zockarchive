"""Dormant catalog visibility boundary.

The public predicate currently admits every ROM. Suppression cannot be enabled
until all independent readers and cached resources are covered and verified.
The internal predicate is reserved for physical scan evidence.
"""

from sqlalchemy import or_, select, true
from sqlalchemy.sql.elements import ColumnElement

from decorators.database import begin_session


def public_catalog_predicate() -> ColumnElement[bool]:
    """Return the current catalog policy, which leaves every row visible."""
    return true()


def public_catalog_is_unrestricted() -> bool:
    """Allow legacy caches only while the catalog policy admits every ROM."""
    return public_catalog_predicate() is true()


def public_rom_loader_criteria():
    """Apply the public policy to ROMs loaded through relationships as well."""
    from sqlalchemy.orm import with_loader_criteria

    from models.rom import Rom

    return with_loader_criteria(Rom, public_catalog_predicate(), include_aliases=True)


def apply_public_rom_loading(query):
    """Filter related ROMs, refreshing any previously loaded physical graph."""
    query = query.options(public_rom_loader_criteria())
    if not public_catalog_is_unrestricted():
        query = query.execution_options(populate_existing=True)
    return query


def physical_catalog_predicate() -> ColumnElement[bool]:
    """Select physical rows for internal source identity reconciliation."""
    return true()


def related_rom_visible(rom_id) -> ColumnElement[bool]:
    """Keep retained or orphaned records while filtering existing ROM owners."""
    from models.rom import Rom

    predicate = public_catalog_predicate()
    if predicate is true():
        return true()
    owner = select(Rom.id).where(Rom.id == rom_id).correlate_except(Rom)
    return or_(~owner.exists(), owner.where(predicate).exists())


def is_public_catalog_rom(rom_id: int) -> bool:
    """Check a related ROM while preserving access to missing legacy owners."""
    predicate = public_catalog_predicate()
    if predicate is true():
        return True
    return get_public_catalog_rom_visibility(rom_id, predicate)


@begin_session
def get_public_catalog_rom_visibility(rom_id: int, predicate, *, session=None) -> bool:
    from models.rom import Rom

    result = session.execute(
        select(predicate).select_from(Rom).where(Rom.id == rom_id)
    ).first()
    return result is None or bool(result[0])


def require_catalog_suppression_coverage() -> None:
    """Fail closed until every public reader and cached resource is covered."""
    raise RuntimeError(
        "Catalog suppression is not supported: reader coverage incomplete"
    )
