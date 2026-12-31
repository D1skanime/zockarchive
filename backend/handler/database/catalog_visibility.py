"""Dormant catalog visibility boundary.

The public predicate currently admits every ROM. Suppression cannot be enabled
until all independent readers and cached resources are covered and verified.
The internal predicate is reserved for physical scan evidence.
"""

from sqlalchemy import true
from sqlalchemy.sql.elements import ColumnElement


def public_catalog_predicate() -> ColumnElement[bool]:
    """Return the current catalog policy, which leaves every row visible."""
    return true()


def physical_catalog_predicate() -> ColumnElement[bool]:
    """Select physical rows for internal source identity reconciliation."""
    return true()


def require_catalog_suppression_coverage() -> None:
    """Fail closed until every public reader and cached resource is covered."""
    raise RuntimeError(
        "Catalog suppression is not supported: reader coverage incomplete"
    )
