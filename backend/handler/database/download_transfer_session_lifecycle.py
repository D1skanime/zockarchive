from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.download_manifest import (
    DownloadManifest,
    DownloadManifestStatus,
)
from models.download_transfer import (
    DownloadOrderEntryStatus,
    DownloadTransferEvent,
    DownloadTransferItem,
    DownloadTransferItemStatus,
    DownloadTransferMode,
    DownloadTransferSession,
    DownloadTransferSessionResult,
    DownloadTransferSessionStatus,
)
from models.rom import Rom

# A multi-file enhanced transfer records at least one progress and one
# completion event per member. Keep the history bounded, but allow the
# supported 80-part (and larger) archives to finish without hitting the cap.
_EVENT_LIMIT = 4096
_TERMINAL_EVENT_RESERVE = 256
_SESSION_RETENTION = timedelta(days=90)
_CLEANUP_BATCH_LIMIT = 100
_MAX_OBSERVED_BYTES = 2**63 - 1
_TERMINAL_ITEMS = {
    DownloadTransferItemStatus.SERVED,
    DownloadTransferItemStatus.VERIFIED,
    DownloadTransferItemStatus.CANCELLED,
    DownloadTransferItemStatus.FAILED,
    DownloadTransferItemStatus.STALE,
}
_TERMINAL_SESSIONS = {
    DownloadTransferSessionStatus.COMPLETED,
    DownloadTransferSessionStatus.CANCELLED,
    DownloadTransferSessionStatus.FAILED,
    DownloadTransferSessionStatus.EXPIRED,
    DownloadTransferSessionStatus.STALE,
}
_ORDER_TERMINAL_ENTRY_STATUSES = {
    DownloadOrderEntryStatus.COMPLETED,
    DownloadOrderEntryStatus.VERIFIED,
    DownloadOrderEntryStatus.CANCELLED,
}


def _as_utc(value: datetime) -> datetime:
    """Normalize MariaDB's naive UTC datetimes before Python comparisons."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class DownloadTransferSessionLifecycleMixin:
    @staticmethod
    def _reconcile_locked(
        transfer: DownloadTransferSession,
        now: datetime,
    ) -> None:
        transfer.observed_bytes = sum(item.observed_bytes for item in transfer.items)
        for item in transfer.items:
            if item.status in _TERMINAL_ITEMS and item.ended_at is None:
                item.ended_at = now
        if any(item.status not in _TERMINAL_ITEMS for item in transfer.items):
            return
        statuses = {item.status for item in transfer.items}
        successful_items = {
            DownloadTransferItemStatus.SERVED,
            DownloadTransferItemStatus.VERIFIED,
        }
        failed_items = {
            DownloadTransferItemStatus.FAILED,
            DownloadTransferItemStatus.STALE,
        }

        # The session is derived from its terminal items. A mixed result is a
        # completed partial delivery, while an entirely failed or cancelled
        # attempt retains the recovery-relevant terminal state.
        if statuses <= successful_items:
            transfer.status = DownloadTransferSessionStatus.COMPLETED
            transfer.result = DownloadTransferSessionResult.SUCCESS
        elif statuses == {DownloadTransferItemStatus.CANCELLED}:
            transfer.status = DownloadTransferSessionStatus.CANCELLED
            transfer.result = DownloadTransferSessionResult.CANCELLED
        elif statuses == {DownloadTransferItemStatus.STALE}:
            transfer.status = DownloadTransferSessionStatus.STALE
            transfer.result = DownloadTransferSessionResult.FAILED
        elif statuses <= failed_items:
            transfer.status = DownloadTransferSessionStatus.FAILED
            transfer.result = DownloadTransferSessionResult.FAILED
        elif statuses & successful_items:
            transfer.status = DownloadTransferSessionStatus.COMPLETED
            transfer.result = DownloadTransferSessionResult.PARTIAL
        elif statuses & failed_items:
            transfer.status = DownloadTransferSessionStatus.FAILED
            transfer.result = DownloadTransferSessionResult.FAILED
        else:
            transfer.status = DownloadTransferSessionStatus.CANCELLED
            transfer.result = DownloadTransferSessionResult.CANCELLED
        if transfer.ended_at is None:
            transfer.ended_at = now

    @begin_session
    def cleanup_sessions(
        self,
        now: datetime | None = None,
        batch_limit: int = _CLEANUP_BATCH_LIMIT,
        session: Session = None,  # type: ignore
    ) -> dict[str, int]:
        """Reconcile expired manifests and remove old terminal history."""
        current_time = now or datetime.now(UTC)
        cutoff = current_time - _SESSION_RETENTION
        limit = min(max(batch_limit, 1), _CLEANUP_BATCH_LIMIT)

        active_sessions = session.scalars(
            select(DownloadTransferSession)
            .join(
                DownloadManifest,
                DownloadManifest.id == DownloadTransferSession.manifest_id,
            )
            .where(
                DownloadTransferSession.status == DownloadTransferSessionStatus.ACTIVE,
                (
                    (DownloadManifest.status != DownloadManifestStatus.VALID)
                    | (DownloadManifest.expires_at <= current_time)
                ),
            )
            .order_by(DownloadTransferSession.id)
            .limit(limit)
            .with_for_update(of=DownloadTransferSession)
        ).all()
        staled = 0
        for transfer in active_sessions:
            transfer.status = DownloadTransferSessionStatus.STALE
            transfer.ended_at = current_time
            candidates = [
                item for item in transfer.items if item.status not in _TERMINAL_ITEMS
            ]
            for item in candidates:
                item.status = DownloadTransferItemStatus.STALE
                item.ended_at = current_time
                ordinal = (
                    session.scalar(
                        select(func.max(DownloadTransferEvent.ordinal)).where(
                            DownloadTransferEvent.session_id == transfer.id
                        )
                    )
                    or 0
                )
                if ordinal >= _EVENT_LIMIT:
                    continue
                session.add(
                    DownloadTransferEvent(
                        session_id=transfer.id,
                        item_id=item.id,
                        ordinal=ordinal + 1,
                        event_type="stale",
                        observed_bytes=item.observed_bytes,
                        error_code=(
                            "manifest_revoked"
                            if transfer.manifest.status
                            is DownloadManifestStatus.REVOKED
                            else "manifest_expired"
                        ),
                        occurred_at=current_time,
                    )
                )
            staled += 1

        terminal_sessions = session.scalars(
            select(DownloadTransferSession)
            .where(
                DownloadTransferSession.status.in_(_TERMINAL_SESSIONS),
                DownloadTransferSession.ended_at.is_not(None),
                DownloadTransferSession.ended_at <= cutoff,
            )
            .order_by(
                DownloadTransferSession.ended_at,
                DownloadTransferSession.id,
            )
            .limit(limit)
            .with_for_update(of=DownloadTransferSession)
        ).all()
        for transfer in terminal_sessions:
            session.delete(transfer)
        session.flush()
        return {"staled": staled, "deleted": len(terminal_sessions)}

    @begin_session
    def create_session(
        self,
        user_id: int,
        manifest_id: str,
        mode: DownloadTransferMode,
        member_ids: set[str] | None = None,
        previous_session_id: str | None = None,
        session: Session = None,  # type: ignore
    ) -> DownloadTransferSession:
        manifest = session.scalar(
            select(DownloadManifest)
            .where(
                DownloadManifest.id == manifest_id, DownloadManifest.user_id == user_id
            )
            .with_for_update(of=DownloadManifest)
        )
        if manifest is None:
            raise ValueError("manifest not found")
        if manifest.status is not DownloadManifestStatus.VALID or _as_utc(
            manifest.expires_at
        ) <= datetime.now(UTC):
            raise ValueError("manifest is not active")
        previous_attempt = None
        if previous_session_id is not None:
            previous_attempt = session.scalar(
                select(DownloadTransferSession)
                .where(
                    DownloadTransferSession.id == previous_session_id,
                    DownloadTransferSession.user_id == user_id,
                )
                .with_for_update(of=DownloadTransferSession)
            )
            if (
                previous_attempt is None
                or previous_attempt.rom_id != manifest.rom_id
                or previous_attempt.mode is not mode
                or previous_attempt.status not in _TERMINAL_SESSIONS
            ):
                raise ValueError("previous transfer is not retryable")
        members = [
            member for component in manifest.components for member in component.members
        ]
        if member_ids is not None:
            members = [member for member in members if member.public_id in member_ids]
            if not members or len(members) != len(member_ids):
                raise ValueError("manifest members not found")
        transfer = DownloadTransferSession(
            user_id=user_id,
            rom_id=manifest.rom_id,
            manifest_id=manifest.id,
            mode=mode,
            parent_session_id=previous_attempt.id if previous_attempt else None,
            attempt_no=(previous_attempt.attempt_no + 1) if previous_attempt else 1,
            selected_items=len(members),
            selected_bytes=sum(member.size_bytes for member in members),
        )
        transfer.items = [
            DownloadTransferItem(
                manifest_member_id=member.id,
                manifest_member_public_id=member.public_id,
                expected_bytes=member.size_bytes,
                expected_sha256=member.sha256,
            )
            for member in members
        ]
        session.add(transfer)
        session.flush()
        # The endpoint serializes the new session after this transaction closes.
        # Load the select-in relationship while the session is still bound.
        _ = transfer.events
        return transfer

    @begin_session
    def get_session(
        self, transfer_id: str, user_id: int, session: Session = None  # type: ignore
    ) -> DownloadTransferSession | None:
        return session.scalar(
            select(DownloadTransferSession).where(
                DownloadTransferSession.id == transfer_id,
                DownloadTransferSession.user_id == user_id,
            )
        )

    @begin_session
    def get_attributed_item(
        self,
        transfer_id: str,
        user_id: int,
        manifest_id: str,
        manifest_member_id: int,
        item_id: int,
        session: Session = None,  # type: ignore
    ) -> DownloadTransferItem | None:
        transfer = session.scalar(
            select(DownloadTransferSession)
            .where(
                DownloadTransferSession.id == transfer_id,
                DownloadTransferSession.user_id == user_id,
                DownloadTransferSession.manifest_id == manifest_id,
            )
            .with_for_update(of=DownloadTransferSession)
        )
        if transfer is None or transfer.status in _TERMINAL_SESSIONS:
            return None
        item = session.scalar(
            select(DownloadTransferItem)
            .where(
                DownloadTransferItem.id == item_id,
                DownloadTransferItem.session_id == transfer_id,
                DownloadTransferItem.manifest_member_id == manifest_member_id,
            )
            .with_for_update(of=DownloadTransferItem)
        )
        if item is None or item.status in _TERMINAL_ITEMS:
            return None
        return item

    @begin_session
    def get_sessions(
        self,
        user_id: int,
        limit: int = 50,
        rom_id: int | None = None,
        manifest_id: str | None = None,
        hidden_platform_ids: Sequence[int] | None = None,
        hidden_rom_ids: Sequence[int] | None = None,
        session: Session = None,  # type: ignore
    ) -> Sequence[DownloadTransferSession]:
        stmt = select(DownloadTransferSession).where(
            DownloadTransferSession.user_id == user_id,
            DownloadTransferSession.dismissed_at.is_(None),
        )
        if rom_id is not None:
            stmt = stmt.where(DownloadTransferSession.rom_id == rom_id)
        if manifest_id is not None:
            stmt = stmt.where(DownloadTransferSession.manifest_id == manifest_id)
        if hidden_platform_ids:
            stmt = stmt.join(Rom).where(Rom.platform_id.not_in(hidden_platform_ids))
        if hidden_rom_ids:
            stmt = stmt.where(DownloadTransferSession.rom_id.not_in(hidden_rom_ids))
        return session.scalars(
            stmt.order_by(DownloadTransferSession.started_at.desc()).limit(
                min(max(limit, 1), 100)
            )
        ).all()

    @begin_session
    def delete_session(
        self,
        transfer_id: str,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> bool:
        transfer = session.scalar(
            select(DownloadTransferSession)
            .where(
                DownloadTransferSession.id == transfer_id,
                DownloadTransferSession.user_id == user_id,
            )
            .with_for_update(of=DownloadTransferSession)
        )
        if transfer is None:
            return False
        if transfer.status not in _TERMINAL_SESSIONS:
            raise ValueError("active session must be cancelled before removal")
        transfer.dismissed_at = datetime.now(UTC)
        return True

    @begin_session
    def delete_item(
        self,
        transfer_id: str,
        user_id: int,
        item_id: int,
        session: Session = None,  # type: ignore
    ) -> bool:
        transfer = session.scalar(
            select(DownloadTransferSession)
            .where(
                DownloadTransferSession.id == transfer_id,
                DownloadTransferSession.user_id == user_id,
            )
            .with_for_update(of=DownloadTransferSession)
        )
        if transfer is None:
            return False
        if transfer.status not in _TERMINAL_SESSIONS:
            raise ValueError("active session must be cancelled before removal")
        item = session.scalar(
            select(DownloadTransferItem)
            .where(
                DownloadTransferItem.id == item_id,
                DownloadTransferItem.session_id == transfer_id,
            )
            .with_for_update(of=DownloadTransferItem)
        )
        if item is None:
            return False
        if item.status not in _TERMINAL_ITEMS:
            raise ValueError("active item must be cancelled before removal")
        item.dismissed_at = datetime.now(UTC)
        if all(candidate.dismissed_at is not None for candidate in transfer.items):
            transfer.dismissed_at = datetime.now(UTC)
        return True

    @begin_session
    def delete_terminal_sessions(
        self,
        user_id: int,
        rom_id: int | None = None,
        session: Session = None,  # type: ignore
    ) -> int:
        stmt = select(DownloadTransferSession).where(
            DownloadTransferSession.user_id == user_id,
            DownloadTransferSession.status.in_(_TERMINAL_SESSIONS),
            DownloadTransferSession.dismissed_at.is_(None),
        )
        if rom_id is not None:
            stmt = stmt.where(DownloadTransferSession.rom_id == rom_id)
        transfers = session.scalars(
            stmt.with_for_update(of=DownloadTransferSession)
        ).all()
        for transfer in transfers:
            transfer.dismissed_at = datetime.now(UTC)
        return len(transfers)

    @begin_session
    def cancel_session(
        self,
        transfer_id: str,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> bool:
        transfer = session.scalar(
            select(DownloadTransferSession)
            .where(
                DownloadTransferSession.id == transfer_id,
                DownloadTransferSession.user_id == user_id,
            )
            .with_for_update(of=DownloadTransferSession)
        )
        if transfer is None:
            return False
        now = datetime.now(UTC)
        transfer.status = DownloadTransferSessionStatus.CANCELLED
        for item in transfer.items:
            if item.status not in _TERMINAL_ITEMS:
                item.status = DownloadTransferItemStatus.CANCELLED
                item.ended_at = now
        self._reconcile_locked(transfer, now)
        return True
