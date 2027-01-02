"""Merge worker attempt statistics with the durable operation baseline."""

from contextlib import contextmanager
from contextvars import ContextVar

_STATS_BASE: ContextVar[tuple[dict, bool, bool] | None] = ContextVar(
    "scan_stats_base", default=None
)


@contextmanager
def bind_scan_stats_base(base, *, total_known=True, retry=False):
    token = _STATS_BASE.set((base, total_known, retry))
    try:
        yield
    finally:
        _STATS_BASE.reset(token)


def merge_scan_stats(stats, base, *, total_known, retry):
    merged = (
        dict(base)
        if retry
        else {key: value + base.get(key, 0) for key, value in stats.items()}
    )
    if not total_known:
        merged.pop("total_roms", None)
    return merged
