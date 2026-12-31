"""Per-user notes on a PC component."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.catalog_rom_fence import lock_catalog_writer_rom
from models.rom import RomComponent, RomComponentNote
from models.user import User


class RomComponentNoteMutationMixin:
    def _get_pc_dlc_component(
        self,
        session: Session,
        rom_id: int,
        component_id: int,
        expected_updated_at: datetime | None = None,
        *,
        with_owned_media: bool = False,
        with_notes: bool = False,
    ) -> RomComponent | None:
        raise NotImplementedError

    @begin_session
    def get_pc_component_notes(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> list[RomComponentNote]:
        if session.get(User, user_id) is None:
            return []
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, with_notes=True
        )
        if component is None:
            return []
        return [
            note
            for note in component.notes
            if note.user_id == user_id or note.is_public
        ]

    @begin_session
    def create_pc_component_note(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        expected_updated_at: datetime,
        title: str,
        content: str = "",
        is_public: bool = False,
        tags: list[str] | None = None,
        session: Session = None,  # type: ignore
    ) -> RomComponentNote | None:
        lock_catalog_writer_rom(session, rom_id)
        if session.get(User, user_id) is None:
            return None
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, expected_updated_at
        )
        if component is None:
            return None
        note = RomComponentNote(
            component_id=component.id,
            user_id=user_id,
            title=title,
            content=content,
            is_public=is_public,
            tags=tags or [],
        )
        session.add(note)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return note

    @begin_session
    def update_pc_component_note(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        note_id: int,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
        **fields: Any,
    ) -> RomComponentNote | None:
        lock_catalog_writer_rom(session, rom_id)
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, expected_updated_at
        )
        if component is None:
            return None
        note = session.scalar(
            select(RomComponentNote).where(
                and_(
                    RomComponentNote.id == note_id,
                    RomComponentNote.component_id == component.id,
                    RomComponentNote.user_id == user_id,
                )
            )
        )
        if note is None:
            return None
        for field in ("title", "content", "is_public", "tags"):
            if field in fields:
                setattr(note, field, fields[field])
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return note

    @begin_session
    def delete_pc_component_note(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        note_id: int,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
    ) -> bool:
        lock_catalog_writer_rom(session, rom_id)
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, expected_updated_at
        )
        if component is None:
            return False
        note = session.scalar(
            select(RomComponentNote).where(
                and_(
                    RomComponentNote.id == note_id,
                    RomComponentNote.component_id == component.id,
                    RomComponentNote.user_id == user_id,
                )
            )
        )
        if note is None:
            return False
        session.delete(note)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return True
