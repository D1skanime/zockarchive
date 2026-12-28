"""Bounded, process-local cache telemetry for the isolated Phase 89 profiler."""

from __future__ import annotations

import sys
from collections import OrderedDict
from dataclasses import fields, is_dataclass
from threading import RLock
from typing import Generic, TypeVar, cast

CachedValue = TypeVar("CachedValue")


class CompatibilityTelemetryCache(Generic[CachedValue]):
    """Instrument legacy resolver dictionaries without changing the source checkout.

    One re-entrant lock makes entries, byte accounting, LRU order, and every
    counter a coherent process-local snapshot. The adapter is profiler-only.
    """

    def __init__(self, *, entry_limit: int, byte_limit: int) -> None:
        self._entries: OrderedDict[tuple[object, ...], tuple[CachedValue, int]] = (
            OrderedDict()
        )
        self._entry_limit = entry_limit
        self._byte_limit = byte_limit
        self._current_bytes = self._peak_entries = self._peak_bytes = 0
        self._hits = self._misses = self._evictions = self._resets = 0
        self._policy_failures = 0
        self._lock = RLock()

    def get(self, key: tuple[object, ...]) -> CachedValue | None:
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                self._misses += 1
                return None
            self._entries.move_to_end(key)
            self._hits += 1
            return entry[0]

    def setdefault(
        self, key: tuple[object, ...], default: CachedValue | None = None
    ) -> CachedValue | None:
        with self._lock:
            entry = self._entries.get(key)
            if entry is not None:
                self._entries.move_to_end(key)
                self._hits += 1
                return entry[0]
            self._misses += 1
            self[key] = cast(CachedValue, default)
            return default

    def __setitem__(self, key: tuple[object, ...], value: CachedValue) -> None:
        with self._lock:
            try:
                size = accounted_size((key, value), self._byte_limit)
            except (RecursionError, TypeError, ValueError):
                self._policy_failures += 1
                return
            if size > self._byte_limit:
                self._policy_failures += 1
                return
            previous = self._entries.pop(key, None)
            if previous is not None:
                self._current_bytes -= previous[1]
            while self._entries and (
                len(self._entries) >= self._entry_limit
                or self._current_bytes + size > self._byte_limit
            ):
                _, (_, evicted_size) = self._entries.popitem(last=False)
                self._current_bytes -= evicted_size
                self._evictions += 1
            if self._current_bytes + size > self._byte_limit:
                self._policy_failures += 1
                return
            self._entries[key] = (value, size)
            self._current_bytes += size
            self._peak_entries = max(self._peak_entries, len(self._entries))
            self._peak_bytes = max(self._peak_bytes, self._current_bytes)

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def values(self) -> tuple[CachedValue, ...]:
        with self._lock:
            return tuple(value for value, _ in self._entries.values())

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._current_bytes = 0
            self._resets += 1

    def metrics(self) -> dict[str, int]:
        with self._lock:
            return {
                "hits": self._hits,
                "misses": self._misses,
                "evictions": self._evictions,
                "resets": self._resets,
                "policy_failures": self._policy_failures,
                "current_entries": len(self._entries),
                "current_bytes": self._current_bytes,
                "peak_entries": self._peak_entries,
                "peak_bytes": self._peak_bytes,
                "entry_limit": self._entry_limit,
                "byte_limit": self._byte_limit,
            }


def accounted_size(value: object, limit: int) -> int:
    """Bound recursive accounting for one compatibility-cache entry."""
    seen: set[int] = set()

    def visit(item: object) -> int:
        identity = id(item)
        if identity in seen:
            return 0
        seen.add(identity)
        size = sys.getsizeof(item)
        if size > limit:
            return size
        if isinstance(item, dict):
            size += sum(visit(key) + visit(member) for key, member in item.items())
        elif isinstance(item, (list, tuple, set, frozenset)):
            size += sum(visit(member) for member in item)
        elif is_dataclass(item) and not isinstance(item, type):
            size += sum(visit(getattr(item, field.name)) for field in fields(item))
        return size

    return visit(value)
