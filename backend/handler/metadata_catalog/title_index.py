"""Bounded generation-scoped title search index construction."""

from sqlalchemy import insert, select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.title_index_keys import normalize_title, title_grams
from models.metadata_catalog import (
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogGenerationState,
)
from models.metadata_catalog_search_index import (
    CatalogSearchTitle,
    CatalogTitleGram,
    CatalogTitleIndexBuild,
)

ENTRY_BATCH_SIZE = 100
GRAM_BATCH_SIZE = 5000


def process_title_index_batch(generation_id: int) -> bool:
    """Commit bounded gram work with its progress in the same transaction."""
    with sync_session.begin() as session:
        build = session.scalar(
            select(CatalogTitleIndexBuild)
            .where(CatalogTitleIndexBuild.generation_id == generation_id)
            .with_for_update()
        )
        if build is None or build.state == "ready":
            return False
        generation = session.get(CatalogGeneration, generation_id)
        if generation is None or generation.state is not CatalogGenerationState.ACTIVE:
            build.state = "paused"
            return False
        build.state = "running"
        rows = session.execute(
            select(CatalogEntry.id, CatalogEntry.title)
            .where(
                CatalogEntry.generation_id == generation_id,
                CatalogEntry.state == CatalogEntryState.ACTIVE,
                CatalogEntry.id > build.cursor,
            )
            .order_by(CatalogEntry.id)
            .limit(ENTRY_BATCH_SIZE)
        ).all()
        if not rows:
            build.state = "ready"
            return False
        payload: list[dict[str, int | bytes]] = []
        for entry_id, title in rows:
            if build.pending_entry_id not in (None, entry_id):
                raise ValueError("title_index_cursor_changed")
            normalized = normalize_title(title)
            grams = title_grams(normalized)
            if build.pending_entry_id is None:
                session.add(
                    CatalogSearchTitle(
                        entry_id=entry_id,
                        generation_id=generation_id,
                        normalized_title=normalized,
                    )
                )
                build.pending_entry_id = entry_id
                build.gram_offset = 0
            remaining = GRAM_BATCH_SIZE - len(payload)
            selected = grams[build.gram_offset : build.gram_offset + remaining]
            payload.extend(
                {"generation_id": generation_id, "gram": gram, "entry_id": entry_id}
                for gram in selected
            )
            build.gram_offset += len(selected)
            if build.gram_offset < len(grams):
                break
            build.cursor = entry_id
            build.pending_entry_id = None
            build.gram_offset = 0
            build.processed += 1
            if len(payload) >= GRAM_BATCH_SIZE:
                break
        if payload:
            session.execute(insert(CatalogTitleGram), payload)
        return True


def build_title_index(generation_id: int) -> None:
    """Run short transactions in the low-priority queue; resume after interruption."""
    try:
        while process_title_index_batch(generation_id):
            pass
    except Exception:
        with sync_session.begin() as session:
            build = session.get(
                CatalogTitleIndexBuild, generation_id, with_for_update=True
            )
            if build is not None and build.state != "ready":
                build.state = "failed"
        raise
