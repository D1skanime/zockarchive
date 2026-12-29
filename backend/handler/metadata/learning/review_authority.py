"""Best-effort notifications of authoritative manual learning changes."""

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from logger.logger import log
from models.intelligence_review import IntelligenceReviewOutbox


def queue_authority_change(session: Session, rom_id: int | None) -> None:
    """Keep diagnostics failure from undoing a manual metadata decision."""
    if rom_id is None:
        return
    try:
        with session.begin_nested():
            session.add(
                IntelligenceReviewOutbox(
                    operation_id="manual",
                    attempt_id="authority",
                    mapping_id=0,
                    rom_id=rom_id,
                    facts={"kind": "authority_changed"},
                )
            )
            session.flush()
    except SQLAlchemyError:
        log.warning("Review authority notification could not be queued")
