"""Locked media-reference reads and the owned-media cleanup intent lifecycle.

`locked_scan_media_references` is read under the catalog parent's write
lock so a concurrent scan cannot delete a file a cleanup worker is about to
act on; the cleanup intent methods track that deferred filesystem deletion
through pending/processing/completed/failed states.
"""

from datetime import datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.owned_media_cleanup import OwnedMediaCleanupIntent, OwnedMediaCleanupState
from models.rom import (
    METADATA_SOURCE_COLUMNS,
    Rom,
    RomComponent,
    RomComponentLocalMedia,
    RomComponentMetadata,
    RomComponentOwnedMedia,
    RomOwnedMedia,
    TrackMeta,
)


class RomMediaCleanupMixin:
    @begin_session
    def locked_scan_media_references(self, rom_id, *, snapshot=False, session=None):
        """Read reference surfaces while holding the catalog parent's write lock."""
        if rom_id is None:
            from handler.database.catalog_media_references import (
                locked_catalog_media_references,
            )

            return locked_catalog_media_references(session)
        rom = (
            session.execute(
                select(Rom.__table__).where(Rom.id == rom_id).with_for_update()
            )
            .mappings()
            .first()
        )
        if rom is None:
            return None if snapshot else []
        if snapshot:
            return dict(rom)
        values = [
            rom["path_cover_s"],
            rom["path_cover_l"],
            rom["path_manual"],
            rom["path_screenshots"],
            *(rom.get(key + "_metadata") for key in METADATA_SOURCE_COLUMNS),
        ]
        components = list(
            session.scalars(
                select(RomComponent.id)
                .where(RomComponent.rom_id == rom_id)
                .with_for_update()
            )
        )
        for model, predicate, field in (
            (RomOwnedMedia, RomOwnedMedia.rom_id == rom_id, "owned_path"),
            (
                RomComponentOwnedMedia,
                RomComponentOwnedMedia.component_id.in_(components),
                "owned_path",
            ),
            (
                RomComponentLocalMedia,
                RomComponentLocalMedia.component_id.in_(components),
                "owned_path",
            ),
            (TrackMeta, TrackMeta.rom_id == rom_id, "cover_path"),
        ):
            values.extend(
                session.scalars(
                    select(getattr(model, field)).where(predicate).with_for_update()
                )
            )
        values.extend(
            dict(row._mapping)
            for row in session.execute(
                select(RomComponentMetadata.__table__)
                .where(RomComponentMetadata.component_id.in_(components))
                .with_for_update()
            )
        )
        return values

    @begin_session
    def create_owned_media_cleanup_intent(
        self,
        rom_id: int,
        media_id: int,
        owned_path: str,
        session: Session = None,  # type: ignore
    ) -> OwnedMediaCleanupIntent | None:
        if not owned_path or owned_path.startswith("/") or ".." in owned_path:
            return None
        existing = session.scalar(
            select(OwnedMediaCleanupIntent).where(
                OwnedMediaCleanupIntent.owned_path == owned_path
            )
        )
        if existing is not None:
            return existing
        intent = OwnedMediaCleanupIntent(
            rom_id=rom_id, media_id=media_id, owned_path=owned_path
        )
        session.add(intent)
        session.flush()
        return intent

    @begin_session
    def mark_owned_media_cleanup_failed(
        self,
        intent_id: int,
        error_code: str,
        next_attempt_at: datetime | None,
        session: Session = None,  # type: ignore
    ) -> OwnedMediaCleanupIntent | None:
        intent = session.get(OwnedMediaCleanupIntent, intent_id)
        if intent is None or intent.state in {
            OwnedMediaCleanupState.COMPLETED,
            OwnedMediaCleanupState.FAILED,
        }:
            return None
        intent.attempt_count = min(intent.attempt_count + 1, 8)
        intent.error_code = error_code[:100]
        intent.next_attempt_at = next_attempt_at
        intent.state = (
            OwnedMediaCleanupState.FAILED
            if intent.attempt_count >= 8
            else OwnedMediaCleanupState.PENDING
        )
        session.flush()
        return intent

    @begin_session
    def claim_owned_media_cleanup_intent(
        self, intent_id: int, session: Session = None  # type: ignore
    ) -> OwnedMediaCleanupIntent | None:
        intent = session.scalar(
            select(OwnedMediaCleanupIntent)
            .where(
                and_(
                    OwnedMediaCleanupIntent.id == intent_id,
                    OwnedMediaCleanupIntent.state == OwnedMediaCleanupState.PENDING,
                )
            )
            .with_for_update()
        )
        if intent is None:
            return None
        intent.state = OwnedMediaCleanupState.PROCESSING
        session.flush()
        return intent

    @begin_session
    def get_due_owned_media_cleanup_intent_ids(
        self, now: datetime, session: Session = None  # type: ignore
    ) -> list[int]:
        return list(
            session.scalars(
                select(OwnedMediaCleanupIntent.id)
                .where(
                    and_(
                        OwnedMediaCleanupIntent.state.in_(
                            [
                                OwnedMediaCleanupState.PENDING,
                                OwnedMediaCleanupState.PROCESSING,
                            ]
                        ),
                        or_(
                            OwnedMediaCleanupIntent.next_attempt_at.is_(None),
                            OwnedMediaCleanupIntent.next_attempt_at <= now,
                        ),
                    )
                )
                .limit(100)
            )
        )

    @begin_session
    def complete_owned_media_cleanup_intent(
        self, intent_id: int, session: Session = None  # type: ignore
    ) -> OwnedMediaCleanupIntent | None:
        intent = session.get(OwnedMediaCleanupIntent, intent_id)
        if intent is None or intent.state != OwnedMediaCleanupState.PROCESSING:
            return None
        intent.state = OwnedMediaCleanupState.COMPLETED
        intent.next_attempt_at = None
        intent.error_code = None
        session.flush()
        return intent
