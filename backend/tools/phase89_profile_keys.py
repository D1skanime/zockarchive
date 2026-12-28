"""Shared deterministic identifiers for isolated Phase 89 profile data."""

from __future__ import annotations


def source_context(scale: str, index: int) -> str:
    """Return the exact resolver input seeded for one selected profile."""
    return f"phase89-{scale}-{index:06d}"


def smoke_cases() -> dict[str, int]:
    """Keep the bounded smoke hit, retraction, and miss indices stable."""
    return {"exact_hit": 3, "candidate_hit": 4, "retracted": 0, "miss": 23}
