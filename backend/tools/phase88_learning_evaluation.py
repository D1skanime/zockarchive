"""Run a deterministic, offline metadata-learning evaluation observation.

The runner accepts only reviewed fixture data and writes below TMPDIR. It never
imports application configuration, contacts services, or accesses game files.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from typing import Any

ELIGIBLE = frozenset({"independently_confirmed", "corrected"})
SPLITS = frozenset({"train", "calibration", "held_out"})
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT / "tools" / "phase88_learning_evaluation_fixture.json"


@dataclass(frozen=True)
class Case:
    identifier: str
    family: str
    split: str
    source: str
    status: str
    target: str | None
    exact_catalog: bool
    candidates: tuple[tuple[str, str], ...]


def output_directory(raw: str) -> Path:
    """Restrict evidence output to the caller's disposable directory."""
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise ValueError("TMPDIR must name a disposable output directory")
    root, destination = Path(tmpdir).resolve(), Path(raw).resolve()
    if destination != root and root not in destination.parents:
        raise ValueError("--output-dir must be below TMPDIR")
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def load_cases(path: Path) -> tuple[dict[str, Any], tuple[Case, ...]]:
    """Validate the small fixture rather than accepting unreviewed labels."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    required = {
        "dataset_version",
        "seed",
        "candidate_revision",
        "catalog_generation",
        "model_reference",
        "cases",
    }
    if not required <= raw.keys() or not isinstance(raw["cases"], list):
        raise ValueError("fixture lacks required versioned fields")
    cases: list[Case] = []
    identities: set[str] = set()
    families: dict[str, str] = {}
    for value in raw["cases"]:
        if (
            not isinstance(value, dict)
            or not {
                "id",
                "family",
                "split",
                "source",
                "label_status",
                "target",
                "exact_catalog",
                "candidates",
            }
            <= value.keys()
        ):
            raise ValueError("fixture case lacks required fields")
        identifier, family, split = value["id"], value["family"], value["split"]
        if (
            not all(
                isinstance(item, str) and item
                for item in (
                    identifier,
                    family,
                    split,
                    value["source"],
                    value["label_status"],
                )
            )
            or split not in SPLITS
        ):
            raise ValueError("fixture contains invalid identity or split")
        if identifier in identities or (
            family in families and families[family] != split
        ):
            raise ValueError("identities and families must not cross splits")
        identities.add(identifier)
        families[family] = split
        candidates = tuple(tuple(item.split("|", 1)) for item in value["candidates"])
        if not candidates or any(
            len(item) != 2 or not all(item) for item in candidates
        ):
            raise ValueError("fixture candidates must be bounded id|title pairs")
        if value["label_status"] in ELIGIBLE and (
            not isinstance(value["target"], str)
            or value["target"] not in {item[0] for item in candidates}
        ):
            raise ValueError("eligible labels require a frozen candidate target")
        cases.append(
            Case(
                identifier,
                family,
                split,
                value["source"],
                value["label_status"],
                value["target"],
                bool(value["exact_catalog"]),
                candidates,
            )
        )
    return raw, tuple(cases)


def score(source: str, title: str) -> float:
    """Use a deterministic lexical ordering baseline, never a probability."""
    return SequenceMatcher(None, source.casefold(), title.casefold()).ratio()


def ranked(case: Case) -> tuple[str, ...]:
    return tuple(
        candidate
        for candidate, _ in sorted(
            case.candidates, key=lambda item: (-score(case.source, item[1]), item[0])
        )
    )


def interval(successes: int, total: int) -> list[float] | None:
    if not total:
        return None
    proportion = successes / total
    spread = 1.96 * (proportion * (1 - proportion) / total) ** 0.5
    return [
        round(max(0.0, proportion - spread), 4),
        round(min(1.0, proportion + spread), 4),
    ]


def evaluate(cases: tuple[Case, ...]) -> dict[str, Any]:
    eligible = [
        case for case in cases if case.split == "held_out" and case.status in ELIGIBLE
    ]
    top1 = sum(ranked(case)[0] == case.target for case in eligible)
    top3 = sum(case.target in ranked(case)[:3] for case in eligible)
    transfer = [case for case in eligible if not case.exact_catalog]
    suggestions = sum(bool(ranked(case)) for case in eligible)
    reference = {
        "held_out_eligible_count": len(eligible),
        "candidate_recall": (
            round(
                sum(case.target in ranked(case) for case in eligible) / len(eligible), 4
            )
            if eligible
            else None
        ),
        "top_1": {
            "value": round(top1 / len(eligible), 4) if eligible else None,
            "uncertainty_95": interval(top1, len(eligible)),
        },
        "top_3": {
            "value": round(top3 / len(eligible), 4) if eligible else None,
            "uncertainty_95": interval(top3, len(eligible)),
        },
        "wrong_assignments": len(eligible) - top1,
        "automatic_coverage": (
            round(suggestions / len(eligible), 4) if eligible else None
        ),
        "suggestions": suggestions,
        "open_cases": sum(case.status == "unresolved" for case in cases),
        "transfer": {
            "eligible_count": len(transfer),
            "top_1": (
                round(
                    sum(ranked(case)[0] == case.target for case in transfer)
                    / len(transfer),
                    4,
                )
                if transfer
                else None
            ),
            "excluded_exact_catalog_cases": len(eligible) - len(transfer),
        },
        "excluded_labels": {
            status: sum(case.status == status for case in cases)
            for status in ("proposed", "retracted", "unresolved")
        },
    }
    exact_only = [case for case in eligible if case.exact_catalog]
    return {
        "exact_only_baseline": {
            "automatic_coverage": (
                round(len(exact_only) / len(eligible), 4) if eligible else None
            ),
            "top_1": 1.0 if exact_only else None,
            "open_cases": len(eligible) - len(exact_only),
        },
        "lexical_reference": reference,
    }


def scale_profile(count: int) -> dict[str, Any]:
    """Measure a bounded in-memory posting traversal, not a service benchmark."""
    postings = {
        f"token-{index % 4096}": tuple(range(index % 32, 32)) for index in range(count)
    }
    samples: list[float] = []
    for index in range(80):
        started = perf_counter_ns()
        sum(len(postings.get(f"token-{(index * 17) % 4096}", ())) for _ in range(24))
        samples.append((perf_counter_ns() - started) / 1_000_000)
    ordered = sorted(samples)
    return {
        "game_count": count,
        "synthetic_history_events": count * 8,
        "synthetic_localized_descriptions": count * 18,
        "candidate_cap": 24,
        "p50_ms": round(median(samples), 4),
        "p95_ms": round(ordered[75], 4),
        "operations_per_decision": 24,
        "throughput_decisions_per_second": round(
            1000 / max(median(samples), 0.0001), 2
        ),
        "process_max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument(
        "--scale-profile", choices=("none", "100k", "500k", "all"), default="none"
    )
    args = parser.parse_args()
    destination = output_directory(args.output_dir)
    metadata, cases = load_cases(args.fixture)
    profiles = {"100k": 100_000, "500k": 500_000}
    selected = (
        profiles
        if args.scale_profile == "all"
        else (
            {args.scale_profile: profiles[args.scale_profile]}
            if args.scale_profile != "none"
            else {}
        )
    )
    observation = {
        "methodology": {
            "synthetic_only": True,
            "production_claim": False,
            "services_contacted": [],
            "provider_calls": 0,
            "durable_data_written": False,
            "rank_scores_are_probabilities": False,
        },
        "versions": {
            key: metadata[key]
            for key in (
                "dataset_version",
                "seed",
                "candidate_revision",
                "catalog_generation",
                "model_reference",
            )
        },
        "evaluation": evaluate(cases),
        "synthetic_scale": {
            name: scale_profile(count) for name, count in selected.items()
        },
    }
    (destination / "phase88-learning-evaluation.json").write_text(
        json.dumps(observation, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "dataset_version": metadata["dataset_version"],
                "profiles": sorted(selected),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
