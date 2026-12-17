from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.download_transfer import (
    DownloadOrderEntryStatus,
    DownloadTransferEvent,
    DownloadTransferItem,
    DownloadTransferItemStatus,
    DownloadTransferMode,
    DownloadTransferSession,
    DownloadTransferSessionStatus,
)

from .download_transfer_session_lifecycle import DownloadTransferSessionLifecycleMixin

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


class DownloadTransferSessionObservationMixin(DownloadTransferSessionLifecycleMixin):
    @begin_session
    def append_observation(
        self,
        transfer_id: str,
        user_id: int,
        item_id: int,
        event_type: str,
        observed_bytes: int = 0,
        error_code: str | None = None,
        sha256: str | None = None,
        session: Session = None,  # type: ignore
    ) -> DownloadTransferEvent:
        if event_type == "served":
            raise ValueError("served is a server fact")
        if event_type not in {
            "handoff",
            "progress",
            "pause",
            "resume",
            "verified",
            "cancel",
            "fail",
        }:
            raise ValueError("invalid event type")
        if observed_bytes < 0 or observed_bytes > _MAX_OBSERVED_BYTES:
            raise ValueError("observed bytes out of bounds")
        if error_code is not None and (
            len(error_code) > 64 or not error_code.isascii()
        ):
            raise ValueError("error code out of bounds")
        transfer = session.scalar(
            select(DownloadTransferSession)
            .where(
                DownloadTransferSession.id == transfer_id,
                DownloadTransferSession.user_id == user_id,
            )
            .with_for_update(of=DownloadTransferSession)
        )
        if transfer is None or transfer.status in _TERMINAL_SESSIONS:
            raise ValueError("session is closed or unavailable")
        item = session.scalar(
            select(DownloadTransferItem)
            .where(
                DownloadTransferItem.id == item_id,
                DownloadTransferItem.session_id == transfer_id,
            )
            .with_for_update(of=DownloadTransferItem)
        )
        if item is None:
            raise ValueError("item not found")
        if item.status in _TERMINAL_ITEMS:
            raise ValueError("item is closed")
        if observed_bytes < item.observed_bytes:
            raise ValueError("observed bytes must be monotonic")
        if event_type == "verified":
            if transfer.mode is DownloadTransferMode.STANDARD:
                raise ValueError("standard transfers cannot verify")
            if item.status not in {
                DownloadTransferItemStatus.ACTIVE,
                DownloadTransferItemStatus.HANDED_TO_BROWSER,
            }:
                raise ValueError("verified requires an active item")
            if observed_bytes != item.expected_bytes or sha256 != item.expected_sha256:
                raise ValueError("local digest does not match manifest")
            next_status = DownloadTransferItemStatus.VERIFIED
        elif event_type == "handoff":
            if item.status is not DownloadTransferItemStatus.QUEUED:
                raise ValueError("handoff requires queued item")
            next_status = DownloadTransferItemStatus.HANDED_TO_BROWSER
        elif event_type == "progress":
            if transfer.mode is DownloadTransferMode.STANDARD:
                raise ValueError("standard transfers do not report progress")
            if item.status not in {
                DownloadTransferItemStatus.QUEUED,
                DownloadTransferItemStatus.ACTIVE,
            }:
                raise ValueError("progress requires a queued or active item")
            next_status = DownloadTransferItemStatus.ACTIVE
        elif event_type == "pause":
            if transfer.mode is DownloadTransferMode.STANDARD:
                raise ValueError("standard transfers cannot pause")
            if item.status not in {
                DownloadTransferItemStatus.ACTIVE,
                DownloadTransferItemStatus.HANDED_TO_BROWSER,
            }:
                raise ValueError("pause requires an active item")
            next_status = DownloadTransferItemStatus.PAUSED
        elif event_type == "resume":
            if (
                transfer.mode is DownloadTransferMode.STANDARD
                or item.status is not DownloadTransferItemStatus.PAUSED
            ):
                raise ValueError("resume requires enhanced paused item")
            next_status = DownloadTransferItemStatus.ACTIVE
        elif event_type == "cancel":
            next_status = DownloadTransferItemStatus.CANCELLED
        else:
            next_status = DownloadTransferItemStatus.FAILED
        ordinal = (
            session.scalar(
                select(func.max(DownloadTransferEvent.ordinal)).where(
                    DownloadTransferEvent.session_id == transfer_id
                )
            )
            or 0
        )
        now = datetime.now(UTC)
        if (
            event_type == "progress"
            and ordinal >= _EVENT_LIMIT - _TERMINAL_EVENT_RESERVE
        ):
            latest_progress = session.scalar(
                select(DownloadTransferEvent)
                .where(
                    DownloadTransferEvent.session_id == transfer_id,
                    DownloadTransferEvent.item_id == item_id,
                    DownloadTransferEvent.event_type == "progress",
                )
                .order_by(DownloadTransferEvent.ordinal.desc())
                .limit(1)
            )
            if latest_progress is not None:
                item.observed_bytes = observed_bytes
                item.status = next_status
                item.started_at = item.started_at or now
                item.last_activity_at = now
                latest_progress.observed_bytes = observed_bytes
                latest_progress.occurred_at = now
                transfer.last_activity_at = now
                self._reconcile_locked(transfer, now)
                session.flush()
                return latest_progress
        if ordinal >= _EVENT_LIMIT:
            raise ValueError("event history is full")
        item.observed_bytes = observed_bytes
        item.status = next_status
        item.started_at = item.started_at or now
        item.last_activity_at = now
        if next_status in _TERMINAL_ITEMS:
            item.ended_at = now
        event = DownloadTransferEvent(
            session_id=transfer_id,
            item_id=item_id,
            ordinal=ordinal + 1,
            event_type=event_type,
            observed_bytes=observed_bytes,
            error_code=error_code,
        )
        session.add(event)
        transfer.last_activity_at = item.last_activity_at
        self._reconcile_locked(transfer, now)
        session.flush()
        return event

    @begin_session
    def mark_served(
        self, transfer_id: str, user_id: int, item_id: int, session: Session = None  # type: ignore
    ) -> DownloadTransferItem:
        transfer = session.scalar(
            select(DownloadTransferSession)
            .where(
                DownloadTransferSession.id == transfer_id,
                DownloadTransferSession.user_id == user_id,
            )
            .with_for_update(of=DownloadTransferSession)
        )
        item = session.scalar(
            select(DownloadTransferItem)
            .where(
                DownloadTransferItem.id == item_id,
                DownloadTransferItem.session_id == transfer_id,
            )
            .with_for_update(of=DownloadTransferItem)
        )
        if transfer is None or item is None or transfer.status in _TERMINAL_SESSIONS:
            raise ValueError("session is closed or unavailable")
        if transfer.mode is DownloadTransferMode.ENHANCED:
            raise ValueError("enhanced transfers require local verification")
        if item.status not in {
            DownloadTransferItemStatus.HANDED_TO_BROWSER,
            DownloadTransferItemStatus.PAUSED,
        }:
            raise ValueError("item is not ready to serve")
        item.status = DownloadTransferItemStatus.SERVED
        item.observed_bytes = item.expected_bytes
        now = datetime.now(UTC)
        item.started_at = item.started_at or now
        item.last_activity_at = now
        item.ended_at = now
        session.add(
            DownloadTransferEvent(
                session_id=transfer_id,
                item_id=item_id,
                ordinal=(
                    session.scalar(
                        select(func.max(DownloadTransferEvent.ordinal)).where(
                            DownloadTransferEvent.session_id == transfer_id
                        )
                    )
                    or 0
                )
                + 1,
                event_type="served",
                observed_bytes=item.expected_bytes,
            )
        )
        transfer.last_activity_at = now
        self._reconcile_locked(transfer, now)
        session.flush()
        return item

    @begin_session
    def mark_stale(
        self,
        transfer_id: str,
        user_id: int,
        item_id: int,
        http_status: int,
        session: Session = None,  # type: ignore
    ) -> DownloadTransferItem:
        if http_status not in {409, 410, 412}:
            raise ValueError("only stale transfer responses can mark an item stale")
        transfer = session.scalar(
            select(DownloadTransferSession)
            .where(
                DownloadTransferSession.id == transfer_id,
                DownloadTransferSession.user_id == user_id,
            )
            .with_for_update(of=DownloadTransferSession)
        )
        item = session.scalar(
            select(DownloadTransferItem)
            .where(
                DownloadTransferItem.id == item_id,
                DownloadTransferItem.session_id == transfer_id,
            )
            .with_for_update(of=DownloadTransferItem)
        )
        if transfer is None or item is None or transfer.status in _TERMINAL_SESSIONS:
            raise ValueError("session is closed or unavailable")
        now = datetime.now(UTC)
        transfer.status = DownloadTransferSessionStatus.STALE
        transfer.last_activity_at = now
        for candidate in transfer.items:
            if candidate.status not in _TERMINAL_ITEMS:
                candidate.status = DownloadTransferItemStatus.STALE
                candidate.ended_at = now
        ordinal = (
            session.scalar(
                select(func.max(DownloadTransferEvent.ordinal)).where(
                    DownloadTransferEvent.session_id == transfer_id
                )
            )
            or 0
        )
        session.add(
            DownloadTransferEvent(
                session_id=transfer_id,
                item_id=item_id,
                ordinal=ordinal + 1,
                event_type="stale",
                observed_bytes=item.observed_bytes,
                error_code=f"http_{http_status}",
            )
        )
        self._reconcile_locked(transfer, now)
        session.flush()
        return item
