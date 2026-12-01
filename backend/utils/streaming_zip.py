"""Bounded ZIP64 streaming for already authorized download sources."""

from __future__ import annotations

import asyncio
import queue
import shutil
import threading
import zipfile
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import BinaryIO, cast

import anyio

from utils.zip_cache import AuthorizedZipSource
from utils.zip_output import ensure_zipfile_writable

_QUEUE_CHUNKS = 8
_QUEUE_CHUNK_BYTES = 256 * 1024
_END = object()


class StreamingZipCancelled(Exception):
    """Stop a producer whose response consumer has disconnected."""


@dataclass(frozen=True)
class _Failure:
    error: Exception


class _QueueOutput:
    """A non-seekable ZIP output with bounded producer backpressure."""

    def __init__(self, events: queue.Queue, cancelled: threading.Event) -> None:
        self._events = events
        self._cancelled = cancelled
        self._position = 0

    def write(self, data: bytes) -> int:
        if self._cancelled.is_set():
            raise StreamingZipCancelled()
        if not data:
            return 0
        while not self._cancelled.is_set():
            try:
                self._events.put(data, timeout=0.1)
                self._position += len(data)
                return len(data)
            except queue.Full:
                continue
        raise StreamingZipCancelled()

    def tell(self) -> int:
        return self._position

    def flush(self) -> None:
        return None

    def seekable(self) -> bool:
        return False


def _publish_terminal(
    events: queue.Queue, event: object, cancelled: threading.Event
) -> None:
    while not cancelled.is_set():
        try:
            events.put(event, timeout=0.1)
            return
        except queue.Full:
            continue


def _produce_zip(
    sources: list[AuthorizedZipSource],
    events: queue.Queue,
    cancelled: threading.Event,
) -> None:
    try:
        ensure_zipfile_writable()
        output = cast(BinaryIO, _QueueOutput(events, cancelled))
        with zipfile.ZipFile(output, "w", allowZip64=True) as archive:
            for source in sources:
                source.context.boundary()
                with source.access.binary_file() as input_file, archive.open(
                    source.entry.download_name, "w", force_zip64=True
                ) as member:
                    shutil.copyfileobj(input_file, member, _QUEUE_CHUNK_BYTES)
                source.context.boundary()
    except StreamingZipCancelled:
        return
    except Exception as error:
        if not cancelled.is_set():
            _publish_terminal(events, _Failure(error), cancelled)
    finally:
        if not cancelled.is_set():
            _publish_terminal(events, _END, cancelled)


async def stream_authorized_zip(
    sources: list[AuthorizedZipSource],
) -> AsyncIterator[bytes]:
    """Yield one ZIP64 stream and release authorized handles on every exit."""
    events: queue.Queue = queue.Queue(maxsize=_QUEUE_CHUNKS)
    cancelled = threading.Event()
    worker = threading.Thread(
        target=_produce_zip,
        args=(sources, events, cancelled),
        name="manifest-zip-stream",
        daemon=True,
    )
    worker.start()
    try:
        while True:
            event = await anyio.to_thread.run_sync(events.get)
            if event is _END:
                return
            if isinstance(event, _Failure):
                raise event.error
            yield event
    except asyncio.CancelledError:
        raise
    finally:
        cancelled.set()
        for source in sources:
            source.access.close()
        await anyio.to_thread.run_sync(worker.join, 1)
