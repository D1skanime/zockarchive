"""Merge a complete immutable base with checked publication changes in pages."""

from collections.abc import Iterator

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata_catalog.import_projection import project_entries
from handler.metadata_catalog.package import CatalogEntryInput
from handler.metadata_catalog.publication_entries import (
    _reject_private_paths,
    publication_entries,
)
from models.metadata_catalog import CatalogEntry
from models.metadata_catalog_selection import CatalogEditorialSelection


def _base_entries(
    session: Session, namespace: str, generation_id: int
) -> Iterator[CatalogEntryInput]:
    after = ""
    while True:
        entries = list(
            session.scalars(
                select(CatalogEntry)
                .where(
                    CatalogEntry.generation_id == generation_id,
                    CatalogEntry.catalog_id > after,
                )
                .order_by(CatalogEntry.catalog_id)
                .limit(100)
            )
        )
        if not entries:
            break
        from handler.metadata_catalog.publication_base_evidence_guard import (
            unsafe_base_evidence_catalogs,
        )

        if unsafe_base_evidence_catalogs(
            session, namespace, generation_id, {entry.catalog_id for entry in entries}
        ):
            raise ValueError("snapshot_retracted_evidence_requires_review")
        projected = project_entries(session, entries)
        for entry in entries:
            value = projected[entry.id]
            _reject_private_paths(value.model_dump(mode="json"))
            yield value
        after = entries[-1].catalog_id


def snapshot_publication_entries(
    session: Session, selection: CatalogEditorialSelection
):
    """Preserve base records by identity while substituting checked changed entries."""
    base = iter(_base_entries(session, selection.namespace, selection.generation_id))
    current = next(base, None)
    for changed, changes in publication_entries(session, selection):
        if changed is None:
            yield None, changes
            continue
        while current is not None and current.catalog_id < changed.catalog_id:
            yield current, []
            current = next(base, None)
        if current is not None and current.catalog_id == changed.catalog_id:
            current = next(base, None)
        yield changed, changes
    while current is not None:
        yield current, []
        current = next(base, None)
