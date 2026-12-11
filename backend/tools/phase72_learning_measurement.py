"""Measure bounded learning retrieval with synthetic data only.

This command deliberately builds an in-process token index instead of opening
the configured database, Valkey, media storage, or a provider client. Its
output is evidence about this synthetic workload, not a production benchmark
or a claim about match quality.
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import re
import resource
import sys
import tracemalloc
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter_ns
from types import ModuleType
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]

ENTRY_COUNT = 100_000
POSTINGS_PER_TOKEN = 64
PLATFORM_ID = 6
TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
ROMAN_NUMBERS = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5"}


def production_candidate_cap() -> int:
    """Read the static production cap without importing configured application code."""
    candidates_module = BACKEND_ROOT / "handler/metadata/learning/candidates.py"
    tree = ast.parse(candidates_module.read_text(encoding="utf-8"))
    for statement in tree.body:
        if (
            isinstance(statement, ast.Assign)
            and len(statement.targets) == 1
            and isinstance(statement.targets[0], ast.Name)
            and statement.targets[0].id == "MAX_CANDIDATES"
            and isinstance(statement.value, ast.Constant)
            and isinstance(statement.value.value, int)
        ):
            return statement.value.value
    raise RuntimeError("could not read MAX_CANDIDATES from the local source tree")


MAX_CANDIDATES = production_candidate_cap()


def load_learning_module(name: str) -> ModuleType:
    """Load a pure local learner module without importing the configured app."""
    package_name = "_phase72_synthetic_learning"
    if package_name not in sys.modules:
        package = ModuleType(package_name)
        package.__path__ = [str(BACKEND_ROOT / "handler/metadata/learning")]
        sys.modules[package_name] = package
    module_name = f"{package_name}.{name}"
    source_path = BACKEND_ROOT / "handler/metadata/learning" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(module_name, source_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load local learner module {name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


FEATURES = load_learning_module("features")
RANKER = load_learning_module("ranker")


def tokens(value: str) -> tuple[str, ...]:
    """Match the projection's normalized token form without booting the app."""
    return tuple(
        sorted(
            {
                ROMAN_NUMBERS.get(token, token)
                for token in FEATURES.normalized_context(value).split()
                if token
            }
        )
    )


@dataclass(frozen=True)
class SyntheticCandidate:
    """Minimal provider-qualified evidence used only by this measurement."""

    candidate_id: int
    platform_id: int
    source_context: str
    provider: str
    provider_id: str
    selected_title: str


@dataclass(frozen=True)
class RankedOutcome:
    """A bounded demonstration result, never a metadata assignment."""

    level: str
    target: str | None
    candidate_count: int
    rank_separation: float | None
    reasons: tuple[str, ...]


class SyntheticProjection:
    """A fixed-size posting index with the same token and candidate limits.

    Posting lists stop at a deterministic limit during construction. Retrieval
    therefore reads a few index entries and ranks no more than the production
    decision cap, rather than comparing a query to every synthetic candidate.
    """

    def __init__(self, candidates: tuple[SyntheticCandidate, ...]) -> None:
        self.candidates = {
            candidate.candidate_id: candidate for candidate in candidates
        }
        self.exact = {
            (candidate.platform_id, candidate.source_context): candidate
            for candidate in candidates
        }
        postings: dict[tuple[int, str], list[int]] = defaultdict(list)
        for candidate in candidates:
            for token in tokens(candidate.selected_title):
                posting = postings[(candidate.platform_id, token)]
                if len(posting) < POSTINGS_PER_TOKEN:
                    posting.append(candidate.candidate_id)
        self.postings = postings

    def exact_match(self, source_context: str) -> SyntheticCandidate | None:
        return self.exact.get((PLATFORM_ID, source_context))

    def retrieve(self, source_context: str) -> tuple[SyntheticCandidate, ...]:
        matches: dict[int, int] = defaultdict(int)
        for token in tokens(source_context):
            for candidate_id in self.postings.get((PLATFORM_ID, token), ()):
                matches[candidate_id] += 1
        ordered = sorted(matches, key=lambda item: (-matches[item], item))
        return tuple(self.candidates[item] for item in ordered[:MAX_CANDIDATES])


def synthetic_candidates() -> tuple[SyntheticCandidate, ...]:
    """Create stable held-out spelling and contrast families plus 100k entries."""
    seed = (
        SyntheticCandidate(
            1,
            PLATFORM_ID,
            "Diablo.III.Reaper.of.Souls",
            "igdb",
            "300",
            "Diablo III: Reaper of Souls",
        ),
        SyntheticCandidate(
            2,
            PLATFORM_ID,
            "Diablo.3.Ripper.of.Souls",
            "igdb",
            "300",
            "Diablo III: Reaper of Souls",
        ),
        SyntheticCandidate(
            3,
            PLATFORM_ID,
            "Diablo.II.Ripper.of.Soul",
            "igdb",
            "200",
            "Diablo II: Ripper of Soul",
        ),
        SyntheticCandidate(
            4,
            PLATFORM_ID,
            "Diablo.IV.Reaper.of.Souls",
            "igdb",
            "400",
            "Diablo IV: Reaper of Souls",
        ),
    )
    filler = tuple(
        SyntheticCandidate(
            candidate_id=index,
            platform_id=PLATFORM_ID if index % 2 else PLATFORM_ID + 1,
            source_context=f"Synthetic.Archive.{index:06d}",
            provider="fixture",
            provider_id=str(index),
            selected_title=f"Synthetic Archive {index:06d}",
        )
        for index in range(len(seed) + 1, ENTRY_COUNT + 1)
    )
    return seed + filler


def ranker() -> Any:
    """Fit the actual local ranker from deterministic synthetic labels only."""
    source = "Dibalo.3.ripper.of.soul"
    examples = (
        RANKER.TrainingExample(
            FEATURES.extract_features(source, "Diablo III: Reaper of Souls"), True
        ),
        RANKER.TrainingExample(
            FEATURES.extract_features(source, "Diablo II: Ripper of Soul"), False
        ),
        RANKER.TrainingExample(
            FEATURES.extract_features(source, "Diablo IV: Reaper of Souls"), False
        ),
    )
    return RANKER.LocalLearningRanker.fit(examples)


def decide(
    projection: SyntheticProjection, model: Any, source_context: str
) -> RankedOutcome:
    """Demonstrate exact, suggestion and open boundaries over one bounded page."""
    exact = projection.exact_match(source_context)
    if exact is not None:
        return RankedOutcome(
            "exact",
            f"{exact.provider}:{exact.provider_id}",
            0,
            None,
            ("exact_context",),
        )
    candidates = projection.retrieve(source_context)
    if len(candidates) >= MAX_CANDIDATES:
        return RankedOutcome(
            "open", None, len(candidates), None, ("candidate_cap_reached",)
        )

    grouped: dict[tuple[str, str], list[SyntheticCandidate]] = defaultdict(list)
    for candidate in candidates:
        grouped[(candidate.provider, candidate.provider_id)].append(candidate)
    ranked: list[tuple[float, tuple[str, str], tuple[str, ...]]] = []
    for target, evidence in grouped.items():
        contexts = {item.source_context for item in evidence}
        outcome = max(
            (
                model.score(
                    FEATURES.extract_features(source_context, item.selected_title),
                    len(contexts),
                )
                for item in evidence
            ),
            key=lambda result: result.score,
        )
        ranked.append((outcome.score, target, outcome.reasons))
    ranked.sort(reverse=True)
    if len(ranked) < 2:
        return RankedOutcome(
            "open", None, len(candidates), None, ("no_rank_competitor",)
        )
    score, target, reasons = ranked[0]
    separation = score - ranked[1][0]
    conflicts = tuple(reason for reason in reasons if reason.startswith("conflicting_"))
    if conflicts:
        return RankedOutcome("open", None, len(candidates), separation, conflicts)
    if "insufficient_confirmed_examples" in reasons or separation < 0.35:
        return RankedOutcome("open", None, len(candidates), separation, reasons)
    return RankedOutcome(
        "suggestion",
        f"{target[0]}:{target[1]}",
        len(candidates),
        separation,
        ("synthetic_independent_contexts", "rank_separated_candidate"),
    )


def timed_decision(
    projection: SyntheticProjection, model: Any, source: str
) -> tuple[RankedOutcome, list[float]]:
    samples: list[float] = []
    outcome: RankedOutcome | None = None
    for _ in range(5):
        started = perf_counter_ns()
        outcome = decide(projection, model, source)
        samples.append((perf_counter_ns() - started) / 1_000_000)
    assert outcome is not None
    return outcome, samples


def safe_output_dir(raw_path: str) -> Path:
    """Allow output only beneath the caller's declared temporary directory."""
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise ValueError("TMPDIR must name the disposable job temporary directory")
    root = Path(tmpdir).resolve()
    destination = Path(raw_path).resolve()
    if destination != root and root not in destination.parents:
        raise ValueError("--output-dir must be inside TMPDIR")
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, help="Directory below TMPDIR")
    args = parser.parse_args()
    output_dir = safe_output_dir(args.output_dir)

    tracemalloc.start()
    build_started = perf_counter_ns()
    projection = SyntheticProjection(synthetic_candidates())
    build_ms = (perf_counter_ns() - build_started) / 1_000_000
    model = ranker()
    exact, exact_samples = timed_decision(
        projection, model, "Diablo.III.Reaper.of.Souls"
    )
    generalization, generalization_samples = timed_decision(
        projection, model, "Dibalo.3.ripper.of.soul"
    )
    contrast, contrast_samples = timed_decision(
        projection, model, "Diablo.II.ripper.of.soul"
    )
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    result = {
        "methodology": {
            "synthetic_only": True,
            "production_claim": False,
            "entry_count": ENTRY_COUNT,
            "candidate_cap": MAX_CANDIDATES,
            "postings_per_token": POSTINGS_PER_TOKEN,
            "services_contacted": [],
            "provider_calls": 0,
            "durable_data_written": False,
        },
        "index": {
            "platform_local": True,
            "posting_keys": len(projection.postings),
            "build_latency_ms": round(build_ms, 3),
        },
        "outcomes": {
            "exact": asdict(exact),
            "held_out_generalization": asdict(generalization),
            "sequel_contrast": asdict(contrast),
        },
        "latency_ms": {
            "exact_samples": [round(value, 3) for value in exact_samples],
            "generalization_samples": [
                round(value, 3) for value in generalization_samples
            ],
            "contrast_samples": [round(value, 3) for value in contrast_samples],
        },
        "resources": {
            "tracemalloc_peak_bytes": peak_bytes,
            "process_max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        },
    }
    result_path = output_dir / "phase72-learning-measurement.json"
    result_path.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
