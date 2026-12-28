"""Shared deterministic identifiers for isolated Phase 89 profile data."""

from __future__ import annotations


def source_context(scale: str, index: int) -> str:
    """Return the exact resolver input seeded for one selected profile."""
    if scale == "smoke":
        case_contexts = {
            0: "phase89-smoke-retracted-amber",
            3: "phase89-smoke-exact-cedar",
            4: "phase89-smoke-candidate-orchid",
            23: "phase89-smoke-miss-onyx",
        }
        if index in case_contexts:
            return case_contexts[index]
    return f"phase89-{scale}-{index:06d}"


def smoke_cases() -> dict[str, dict[str, int | bool | str]]:
    """Declare the resolver contract for each bounded smoke observation."""
    return {
        "exact_hit": {
            "index": 3,
            "level": "exact",
            "target_present": True,
            "exact_links": 1,
            "candidates": 0,
        },
        "candidate_hit": {
            "index": 4,
            "level": "open",
            "target_present": False,
            "exact_links": 0,
            "candidates": 2,
        },
        "retracted": {
            "index": 0,
            "level": "open",
            "target_present": False,
            "exact_links": 0,
            "candidates": 0,
        },
        "miss": {
            "index": 23,
            "level": "open",
            "target_present": False,
            "exact_links": 0,
            "candidates": 0,
        },
    }


def smoke_case_for_index(index: int) -> tuple[str, dict[str, int | bool | str]] | None:
    """Find the declared smoke case without treating fixture names as results."""
    return next(
        (
            (name, case)
            for name, case in smoke_cases().items()
            if case["index"] == index
        ),
        None,
    )
