"""Write one disposable, fixture-only Phase 90 learning comparison report.

The command accepts the reviewed synthetic fixture only. It does not load
configuration, connect to services, access game files, or activate a model.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT / "tools" / "phase90_learning_evaluation_fixture.json"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from handler.metadata.learning.phase90_evaluator import evaluate  # noqa: E402


def output_directory(raw: str) -> Path:
    """Restrict disposable evidence to the caller-provided TMPDIR tree."""
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise ValueError("TMPDIR must name a disposable output directory")
    root, destination = Path(tmpdir).resolve(), Path(raw).resolve()
    if destination != root and root not in destination.parents:
        raise ValueError("--output-dir must be below TMPDIR")
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def load_fixture(path: Path) -> dict[str, Any]:
    """Accept only the reviewed immutable fixture, never arbitrary payloads."""
    if path.resolve() != DEFAULT_FIXTURE.resolve():
        raise ValueError("only the reviewed Phase 90 fixture may be evaluated")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("fixture root must be an object")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    args = parser.parse_args()
    destination = output_directory(args.output_dir)
    fixture = load_fixture(args.fixture)
    report = {
        "methodology": {
            "synthetic_only": True,
            "production_claim": False,
            "services_contacted": [],
            "provider_calls": 0,
            "durable_data_written": False,
            "rank_scores_are_probabilities": False,
            "model_activation": False,
            "external_access": False,
        },
        "evaluation": evaluate(fixture),
    }
    (destination / "phase90-learning-evaluation.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({"dataset_version": fixture["dataset_version"], "arms": 4}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
