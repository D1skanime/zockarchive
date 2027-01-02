"""Completion fencing for post-identification scan work."""

from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from functools import wraps
from typing import ParamSpec, TypeVar

from logger.logger import log
from models.rom import Rom

P = ParamSpec("P")
T = TypeVar("T")


class IdentificationCompletion:
    """Commit a persisted scan child even when optional follow-up work fails."""

    def __init__(self):
        self.rom: Rom | None = None
        self.completed = False

    def bind(self, rom: Rom) -> None:
        self.rom = rom

    def record(self, rom: Rom) -> None:
        from handler.scan_metadata_result import transfer_scan_decision_attribution
        from handler.scan_operation_checkpoint import record_completed_game

        # Media publication can reload the same ROM after bind(), discarding its
        # transient facts. Restore only the facts of this exact scan identity.
        if self.rom is not None and self.rom.id is not None and self.rom.id == rom.id:
            transfer_scan_decision_attribution(self.rom, rom)
            if hasattr(self.rom, "_folder_scan_newly_added"):
                rom._folder_scan_newly_added = self.rom._folder_scan_newly_added
            if hasattr(self.rom, "_folder_scan_media_counts"):
                rom._folder_scan_media_counts = self.rom._folder_scan_media_counts
        record_completed_game(rom)
        self.completed = True

    def finalize(self, *, preserve_error: bool) -> None:
        if self.rom is None or self.completed:
            return
        try:
            self.record(self.rom)
        except Exception:
            if not preserve_error:
                raise
            log.exception("Scan completion checkpoint could not be committed")


_CURRENT: ContextVar[IdentificationCompletion | None] = ContextVar(
    "scan_identification_completion", default=None
)


def protect_identification_completion(
    function: Callable[P, Awaitable[T]],
) -> Callable[P, Awaitable[T]]:
    """Keep a post-scan exception from bypassing selected-child retirement."""

    @wraps(function)
    async def guarded(*args: P.args, **kwargs: P.kwargs) -> T:
        completion = IdentificationCompletion()
        token = _CURRENT.set(completion)
        try:
            try:
                result = await function(*args, **kwargs)
            except BaseException as error:
                from handler.database.catalog_rom_fence import CatalogFenceUnavailable
                from handler.database.scan_write_fence import ScanWriteRejected
                from handler.scan_operation_checkpoint import SourceEvidenceRejected

                # A revoked source or attempt cannot authorize a completion write.
                if isinstance(
                    error,
                    (
                        CatalogFenceUnavailable,
                        ScanWriteRejected,
                        SourceEvidenceRejected,
                    ),
                ):
                    raise
                completion.finalize(preserve_error=True)
                raise
            completion.finalize(preserve_error=False)
            return result
        finally:
            _CURRENT.reset(token)

    return guarded


def bind_identification_completion(rom: Rom) -> None:
    rom._folder_scan_media_counts = {}
    completion = _CURRENT.get()
    if completion is not None:
        completion.bind(rom)


def add_identification_media_counts(counts):
    completion = _CURRENT.get()
    if completion is not None and completion.rom is not None:
        stored = completion.rom._folder_scan_media_counts
        for key, value in counts.items():
            stored[key] = stored.get(key, 0) + value


def record_identification_completion(rom: Rom) -> None:
    completion = _CURRENT.get()
    if completion is None:
        from handler.scan_operation_checkpoint import record_completed_game

        record_completed_game(rom)
        return
    completion.record(rom)
