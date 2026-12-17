import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from decorators.database import begin_session
from models.download_manifest import (
    DownloadManifest,
    DownloadManifestOrder,
    DownloadManifestPlanEntryKind,
    DownloadManifestStatus,
)
from models.download_transfer import (
    DownloadOrder,
    DownloadOrderAttempt,
    DownloadOrderAttemptStatus,
    DownloadOrderEntry,
    DownloadOrderEntryStatus,
    DownloadOrderFactKind,
    DownloadOrderObservation,
    DownloadOrderPartFact,
    DownloadOrderStatus,
    DownloadTransferItemStatus,
    DownloadTransferMode,
    DownloadTransferSessionStatus,
)

# A multi-file enhanced transfer records at least one progress and one
# completion event per member. Keep the history bounded, but allow the
# supported 80-part (and larger) archives to finish without hitting the cap.
_EVENT_LIMIT = 4096
_TERMINAL_EVENT_RESERVE = 256
_SESSION_RETENTION = timedelta(days=90)
_CLEANUP_BATCH_LIMIT = 100
_MAX_OBSERVED_BYTES = 2**63 - 1
# Enhanced transfers refresh their active attempt whenever the browser observes
# progress. Keep the server-side reclaim window above the browser's inactivity
# timeout so a living transfer is never replaced merely because a request is slow.
_ORDER_CLAIM_STALE_AFTER = timedelta(seconds=60)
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
_NATIVE_BROWSER_OUTCOME_UNKNOWN = "native_browser_outcome_unknown"


def _is_native_handoff_history_entry(entry: DownloadOrderEntry) -> bool:
    """Identify a closed browser handoff without inferring local completion."""
    if entry.status is not DownloadOrderEntryStatus.FAILED or entry.claim_token:
        return False
    latest_attempt = max(
        entry.attempts, key=lambda attempt: attempt.sequence, default=None
    )
    return (
        latest_attempt is not None
        and latest_attempt.status is DownloadOrderAttemptStatus.FAILED
        and latest_attempt.error_code == _NATIVE_BROWSER_OUTCOME_UNKNOWN
    )


class DownloadOrderHandlerMixin:
    @staticmethod
    def _response_order_statement():
        """Load every relationship needed after the repository session closes."""
        return select(DownloadOrder).options(
            joinedload(DownloadOrder.rom),
            joinedload(DownloadOrder.manifest)
            .selectinload(DownloadManifest.order)
            .selectinload(DownloadManifestOrder.entries),
            selectinload(DownloadOrder.entries).selectinload(
                DownloadOrderEntry.attempts
            ),
        )

    def _load_response_order(
        self, session: Session, order_id: str, user_id: int
    ) -> DownloadOrder | None:
        return session.scalar(
            self._response_order_statement().where(
                DownloadOrder.id == order_id, DownloadOrder.user_id == user_id
            )
        )

    @staticmethod
    def _reconcile_order_locked(order: DownloadOrder) -> None:
        """Derive only durable/verified aggregate state from non-overlapping entries."""
        entries = order.entries
        if not entries or any(
            entry.status not in _ORDER_TERMINAL_ENTRY_STATUSES for entry in entries
        ):
            return
        if all(
            entry.status
            in {
                DownloadOrderEntryStatus.COMPLETED,
                DownloadOrderEntryStatus.VERIFIED,
            }
            for entry in entries
        ):
            order.status = DownloadOrderStatus.COMPLETED
        else:
            order.status = DownloadOrderStatus.CANCELLED

    @begin_session
    def create_or_get_order(
        self,
        user_id: int,
        manifest_id: str,
        mode: DownloadTransferMode,
        session: Session = None,  # type: ignore
    ) -> DownloadOrder:
        """Return one active order whose visible entries still cover its manifest plan."""
        manifest = session.scalar(
            select(DownloadManifest)
            .where(
                DownloadManifest.id == manifest_id,
                DownloadManifest.user_id == user_id,
                DownloadManifest.status == DownloadManifestStatus.VALID,
            )
            .with_for_update(of=DownloadManifest)
        )
        if manifest is None or manifest.order is None:
            raise ValueError("manifest order is unavailable")
        existing = session.scalar(
            select(DownloadOrder)
            .where(
                DownloadOrder.user_id == user_id,
                DownloadOrder.manifest_id == manifest.id,
                DownloadOrder.mode == mode,
                DownloadOrder.status == DownloadOrderStatus.ACTIVE,
                DownloadOrder.dismissed_at.is_(None),
            )
            .with_for_update(of=DownloadOrder)
        )
        if existing is not None:
            response_order = self._load_response_order(session, existing.id, user_id)
            assert response_order is not None
            # A new start deliberately reuses this order, so restore entries hidden
            # from history and keep the manifest-to-order mapping total.
            for entry in response_order.entries:
                entry.dismissed_at = None
            return response_order
        plan_entries = [
            entry
            for entry in manifest.order.entries
            if entry.kind is not DownloadManifestPlanEntryKind.DIGEST_BLOCK
        ]
        if not plan_entries:
            raise ValueError("manifest order has no deliverable entries")
        order = DownloadOrder(
            user_id=user_id,
            rom_id=manifest.rom_id,
            manifest_id=manifest.id,
            manifest_order_id=manifest.order.id,
            mode=mode,
        )
        order.entries = [
            DownloadOrderEntry(
                plan_entry_id=entry.id,
                ordinal=entry.ordinal,
                expected_bytes=entry.byte_length,
            )
            for entry in plan_entries
        ]
        session.add(order)
        session.flush()
        response_order = self._load_response_order(session, order.id, user_id)
        assert response_order is not None
        return response_order

    @begin_session
    def get_order(
        self, order_id: str, user_id: int, session: Session = None  # type: ignore
    ) -> DownloadOrder | None:
        return self._load_response_order(session, order_id, user_id)

    @begin_session
    def get_orders(
        self, user_id: int, session: Session = None  # type: ignore
    ) -> Sequence[DownloadOrder]:
        return session.scalars(
            self._response_order_statement()
            .where(
                DownloadOrder.user_id == user_id,
                DownloadOrder.dismissed_at.is_(None),
            )
            .order_by(DownloadOrder.updated_at.desc())
            .limit(100)
        ).all()

    @begin_session
    def dismiss_inactive_orders(
        self,
        user_id: int,
        rom_id: int | None = None,
        session: Session = None,  # type: ignore
    ) -> int:
        """Hide only orders without an active server-side claim from this overview."""
        stmt = (
            select(DownloadOrder)
            .options(selectinload(DownloadOrder.entries))
            .where(
                DownloadOrder.user_id == user_id,
                DownloadOrder.dismissed_at.is_(None),
            )
        )
        if rom_id is not None:
            stmt = stmt.where(DownloadOrder.rom_id == rom_id)
        orders = session.scalars(stmt.with_for_update(of=DownloadOrder)).all()
        dismissed = 0
        for order in orders:
            if any(
                entry.status is DownloadOrderEntryStatus.ACTIVE
                for entry in order.entries
            ):
                continue
            order.dismissed_at = datetime.now(UTC)
            dismissed += 1
        return dismissed

    @begin_session
    def dismiss_inactive_order_entry(
        self,
        order_id: str,
        entry_id: str,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> bool:
        """Hide one retained entry without interrupting a live server claim."""
        order = session.scalar(
            select(DownloadOrder)
            .options(
                selectinload(DownloadOrder.entries).selectinload(
                    DownloadOrderEntry.attempts
                )
            )
            .where(
                DownloadOrder.id == order_id,
                DownloadOrder.user_id == user_id,
                DownloadOrder.dismissed_at.is_(None),
            )
            .with_for_update(of=DownloadOrder)
        )
        if order is None:
            return False
        entry = session.scalar(
            select(DownloadOrderEntry)
            .where(
                DownloadOrderEntry.id == entry_id,
                DownloadOrderEntry.order_id == order.id,
                DownloadOrderEntry.dismissed_at.is_(None),
            )
            .with_for_update(of=DownloadOrderEntry)
        )
        if entry is None:
            return False
        if (
            entry.status not in _ORDER_TERMINAL_ENTRY_STATUSES
            and not _is_native_handoff_history_entry(entry)
        ):
            raise ValueError("order entry is not dismissible history")
        entry.dismissed_at = datetime.now(UTC)
        if all(candidate.dismissed_at is not None for candidate in order.entries):
            order.dismissed_at = entry.dismissed_at
        return True

    @begin_session
    def claim_order_entry(
        self,
        order_id: str,
        entry_id: str,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> DownloadOrderAttempt:
        """Atomically claim one queued/retryable entry; only this lock grants work."""
        entry = session.scalar(
            select(DownloadOrderEntry)
            .join(DownloadOrder)
            .where(
                DownloadOrderEntry.id == entry_id,
                DownloadOrderEntry.order_id == order_id,
                DownloadOrder.user_id == user_id,
                DownloadOrder.status == DownloadOrderStatus.ACTIVE,
                DownloadOrderEntry.dismissed_at.is_(None),
            )
            .with_for_update(of=DownloadOrderEntry)
        )
        if entry is None:
            raise ValueError("order entry not found")
        if entry.status == DownloadOrderEntryStatus.ACTIVE:
            attempt = session.scalar(
                select(DownloadOrderAttempt)
                .where(
                    DownloadOrderAttempt.id == entry.claim_token,
                    DownloadOrderAttempt.entry_id == entry.id,
                    DownloadOrderAttempt.status == DownloadOrderAttemptStatus.ACTIVE,
                )
                .with_for_update(of=DownloadOrderAttempt)
            )
            if attempt is None:
                raise ValueError("order entry has an invalid active claim")
            now = datetime.now(UTC)
            if attempt.updated_at + _ORDER_CLAIM_STALE_AFTER > now:
                raise ValueError("order entry is already claimed")
            attempt.status = DownloadOrderAttemptStatus.FAILED
            attempt.error_code = "stale_order_claim"
            attempt.ended_at = now
            entry.claim_token = None
            entry.status = DownloadOrderEntryStatus.QUEUED
        if entry.status in _ORDER_TERMINAL_ENTRY_STATUSES:
            raise ValueError("order entry is terminal")
        sequence = max((attempt.sequence for attempt in entry.attempts), default=0) + 1
        attempt = DownloadOrderAttempt(
            id=str(uuid.uuid4()), entry_id=entry.id, sequence=sequence
        )
        entry.status = DownloadOrderEntryStatus.ACTIVE
        entry.claim_token = attempt.id
        session.add(attempt)
        session.flush()
        return attempt

    @begin_session
    def observe_order_attempt(
        self,
        order_id: str,
        entry_id: str,
        attempt_id: str,
        user_id: int,
        observed_bytes: int,
        session: Session = None,  # type: ignore
    ) -> DownloadOrderAttempt:
        if observed_bytes < 0:
            raise ValueError("observed bytes out of bounds")
        attempt = session.scalar(
            select(DownloadOrderAttempt)
            .join(DownloadOrderEntry)
            .join(DownloadOrder)
            .where(
                DownloadOrderAttempt.id == attempt_id,
                DownloadOrderEntry.id == entry_id,
                DownloadOrder.id == order_id,
                DownloadOrder.user_id == user_id,
            )
            .with_for_update(of=DownloadOrderAttempt)
        )
        if attempt is None or attempt.status is not DownloadOrderAttemptStatus.ACTIVE:
            raise ValueError("attempt is closed or unavailable")
        entry = attempt.entry
        if entry.claim_token != attempt.id or observed_bytes > entry.expected_bytes:
            raise ValueError("invalid attempt observation")
        attempt.observed_bytes = observed_bytes
        session.add(
            DownloadOrderObservation(
                attempt_id=attempt.id, byte_offset=0, byte_length=observed_bytes
            )
        )
        return attempt

    @begin_session
    def finish_order_attempt(
        self,
        order_id: str,
        entry_id: str,
        attempt_id: str,
        user_id: int,
        outcome: DownloadOrderAttemptStatus,
        durable: bool = False,
        verified: bool = False,
        error_code: str | None = None,
        session: Session = None,  # type: ignore
    ) -> DownloadOrderAttempt:
        """Close a claim without allowing retry observations to inflate totals."""
        attempt = session.scalar(
            select(DownloadOrderAttempt)
            .join(DownloadOrderEntry)
            .join(DownloadOrder)
            .where(
                DownloadOrderAttempt.id == attempt_id,
                DownloadOrderEntry.id == entry_id,
                DownloadOrder.id == order_id,
                DownloadOrder.user_id == user_id,
            )
            .with_for_update(of=DownloadOrderAttempt)
        )
        if attempt is None or attempt.status is not DownloadOrderAttemptStatus.ACTIVE:
            raise ValueError("attempt is closed or unavailable")
        entry = attempt.entry
        if entry.claim_token != attempt.id:
            raise ValueError("attempt no longer owns entry claim")
        if outcome is DownloadOrderAttemptStatus.COMPLETED and not durable:
            raise ValueError("completed attempt requires durable fact")
        if verified and not durable:
            raise ValueError("verified fact requires durable fact")
        now = datetime.now(UTC)
        attempt.status = outcome
        attempt.error_code = error_code
        attempt.ended_at = now
        entry.claim_token = None
        if durable:
            entry.durable_bytes = entry.expected_bytes
            session.add(
                DownloadOrderPartFact(
                    attempt_id=attempt.id,
                    kind=DownloadOrderFactKind.DURABLE,
                    byte_length=entry.expected_bytes,
                )
            )
        if verified:
            entry.verified_bytes = entry.expected_bytes
            session.add(
                DownloadOrderPartFact(
                    attempt_id=attempt.id,
                    kind=DownloadOrderFactKind.VERIFIED,
                    byte_length=entry.expected_bytes,
                )
            )
        if outcome is DownloadOrderAttemptStatus.COMPLETED:
            entry.status = (
                DownloadOrderEntryStatus.VERIFIED
                if verified
                else DownloadOrderEntryStatus.COMPLETED
            )
        elif outcome is DownloadOrderAttemptStatus.CANCELLED:
            entry.status = DownloadOrderEntryStatus.CANCELLED
        else:
            entry.status = DownloadOrderEntryStatus.FAILED
        self._reconcile_order_locked(entry.order)
        return attempt
