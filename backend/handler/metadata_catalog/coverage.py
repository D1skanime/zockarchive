"""Incremental, generation-bound catalog description coverage projection."""

from collections import Counter, defaultdict

from sqlalchemy import func, select

from handler.database.base_handler import sync_session
from models.metadata_catalog import (
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogLocalizedText,
)
from models.metadata_catalog_coverage import (
    CatalogCoverageBuild,
    CatalogCoveragePlatform,
)

BATCH_SIZE = 250
LOCALES = (
    "bg-BG",
    "cs-CZ",
    "de-DE",
    "en-GB",
    "en-US",
    "es-ES",
    "fr-FR",
    "hu-HU",
    "it-IT",
    "ja-JP",
    "ko-KR",
    "pl-PL",
    "pt-BR",
    "ro-RO",
    "ru-RU",
    "tr-TR",
    "zh-CN",
    "zh-TW",
)


def process_coverage_batch(generation_id: int) -> bool:
    """Commit one batch and its cursor atomically; return whether work remains."""
    with sync_session.begin() as session:
        build = session.scalar(
            select(CatalogCoverageBuild)
            .where(CatalogCoverageBuild.generation_id == generation_id)
            .with_for_update()
        )
        if build is None or build.state == "ready":
            return False
        # The generation switch locks the same row before retiring it. Hold the
        # lock through the batch and its ready state so they cannot race.
        generation = session.get(CatalogGeneration, generation_id, with_for_update=True)
        if generation is None or generation.state is not CatalogGenerationState.ACTIVE:
            build.state = "paused"
            return False
        build.state = "running"
        rows = session.execute(
            select(CatalogEntry.id, CatalogEntry.platform_key)
            .where(
                CatalogEntry.generation_id == generation_id,
                CatalogEntry.state == CatalogEntryState.ACTIVE,
                CatalogEntry.id > build.cursor,
            )
            .order_by(CatalogEntry.id)
            .limit(BATCH_SIZE)
        ).all()
        if not rows:
            build.state = "ready"
            return False
        platforms = {
            entry_id: (platform is None, platform or "") for entry_id, platform in rows
        }
        totals = Counter(platforms.values())
        counts: defaultdict[tuple[bool, str], Counter[str]] = defaultdict(Counter)
        texts = session.execute(
            select(CatalogLocalizedText.entry_id, CatalogLocalizedText.locale).where(
                CatalogLocalizedText.entry_id.in_(platforms),
                CatalogLocalizedText.field == "description",
                CatalogLocalizedText.locale.in_(LOCALES),
                func.trim(CatalogLocalizedText.value) != "",
            )
        )
        for entry_id, locale in texts:
            counts[platforms[entry_id]][locale] += 1
        current = {
            (item.platform_missing, item.platform_key): item
            for item in session.scalars(
                select(CatalogCoveragePlatform).where(
                    CatalogCoveragePlatform.generation_id == generation_id,
                    CatalogCoveragePlatform.platform_key.in_(
                        {key for _, key in totals}
                    ),
                )
            )
        }
        for key, total in totals.items():
            item = current.get(key)
            if item is None:
                item = CatalogCoveragePlatform(
                    generation_id=generation_id,
                    platform_missing=key[0],
                    platform_key=key[1],
                    total=0,
                    descriptions={},
                )
                session.add(item)
            item.total += total
            values = dict(item.descriptions)
            for locale, count in counts[key].items():
                values[locale] = values.get(locale, 0) + count
            item.descriptions = values
        build.cursor = rows[-1].id
        build.processed += len(rows)
        return True


def build_coverage(generation_id: int) -> None:
    """Run bounded transactions in the low-priority queue; restart from cursor."""
    try:
        while process_coverage_batch(generation_id):
            pass
    except Exception:
        with sync_session.begin() as session:
            build = session.get(
                CatalogCoverageBuild, generation_id, with_for_update=True
            )
            if build is not None and build.state != "ready":
                build.state = "failed"
        raise
