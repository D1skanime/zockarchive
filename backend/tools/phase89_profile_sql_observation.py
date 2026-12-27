"""Thread-safe, value-free SQL observation for the Phase 89 profiler."""

from __future__ import annotations

import hashlib
import re
import threading
from collections import Counter
from typing import Any

FINGERPRINT_LITERAL = re.compile(r"'(?:''|[^'])*'|\b\d+(?:\.\d+)?\b")
FINGERPRINT_SPACE = re.compile(r"\s+")


class SqlObservation:
    """Capture bounded statement counts and supported plans from one profile run.

    The callback can run on concurrent worker threads. One re-entrant lock keeps
    counts and plan capture coherent while allowing a driver's nested EXPLAIN
    callback to observe the capture guard without deadlocking.
    """

    def __init__(self) -> None:
        self._counts: Counter[str] = Counter()
        self._plans: dict[str, list[str]] = {}
        self._capturing_plan = False
        self._lock = threading.RLock()

    @staticmethod
    def fingerprint(statement: str) -> str:
        """Return a short digest after replacing literal values."""
        normalized = FINGERPRINT_SPACE.sub(
            " ", FINGERPRINT_LITERAL.sub("?", statement)
        ).strip()
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]

    def before_execute(
        self,
        connection: Any,
        _cursor: Any,
        statement: str,
        parameters: Any,
        _context: Any,
        _executemany: bool,
    ) -> None:
        """Count a statement and, once, retain only a supported hashed plan."""
        with self._lock:
            if self._capturing_plan:
                return
            fingerprint = self.fingerprint(statement)
            self._counts[fingerprint] += 1
            if (
                not statement.lstrip().upper().startswith("SELECT")
                or fingerprint in self._plans
                or len(self._plans) >= 20
            ):
                return
            self._capturing_plan = True
            try:
                rows = connection.exec_driver_sql(
                    "EXPLAIN " + statement, parameters
                ).fetchall()
                self._plans[fingerprint] = [
                    hashlib.sha256(repr(tuple(row)).encode()).hexdigest()[:16]
                    for row in rows[:10]
                ]
            except Exception:
                self._plans[fingerprint] = ["unsupported"]
            finally:
                self._capturing_plan = False

    def snapshot(self) -> tuple[dict[str, int], dict[str, list[str]]]:
        """Return detached, value-free copies after concurrent work completes."""
        with self._lock:
            return dict(self._counts), {
                fingerprint: list(plan) for fingerprint, plan in self._plans.items()
            }
