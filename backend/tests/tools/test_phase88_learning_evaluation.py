from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
MODULE_PATH = REPO_ROOT / "backend" / "tools" / "phase88_learning_evaluation.py"


@pytest.fixture(scope="session", autouse=True)
def setup_database() -> None:
    """The offline evaluator must not require configured application services."""


@pytest.fixture(autouse=True)
def clear_database() -> None:
    """Keep the evaluator contract test free of shared database cleanup."""


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "phase88_learning_evaluation", MODULE_PATH
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_fixture_separates_exact_baseline_and_excludes_non_labels():
    module = _load_module()
    _, cases = module.load_cases(module.DEFAULT_FIXTURE)

    result = module.evaluate(cases)

    assert result["exact_only_baseline"] == {
        "automatic_coverage": 0.5,
        "top_1": 1.0,
        "open_cases": 1,
    }
    reference = result["lexical_reference"]
    assert reference["held_out_eligible_count"] == 2
    assert reference["transfer"]["eligible_count"] == 1
    assert reference["transfer"]["excluded_exact_catalog_cases"] == 1
    assert reference["excluded_labels"] == {
        "proposed": 1,
        "retracted": 1,
        "unresolved": 1,
    }


def test_fixture_rejects_a_title_family_crossing_splits(tmp_path: Path):
    module = _load_module()
    fixture = json.loads(module.DEFAULT_FIXTURE.read_text(encoding="utf-8"))
    fixture["cases"][4]["family"] = fixture["cases"][0]["family"]
    invalid_fixture = tmp_path / "invalid.json"
    invalid_fixture.write_text(json.dumps(fixture), encoding="utf-8")

    with pytest.raises(ValueError, match="families must not cross splits"):
        module.load_cases(invalid_fixture)


def test_main_writes_only_a_disposable_offline_observation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    module = _load_module()
    output_dir = tmp_path / "phase88"
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "phase88_learning_evaluation.py",
            "--output-dir",
            str(output_dir),
            "--scale-profile",
            "100k",
        ],
    )

    assert module.main() == 0

    observation = json.loads(
        (output_dir / "phase88-learning-evaluation.json").read_text(encoding="utf-8")
    )
    assert observation["methodology"] == {
        "synthetic_only": True,
        "production_claim": False,
        "services_contacted": [],
        "provider_calls": 0,
        "durable_data_written": False,
        "rank_scores_are_probabilities": False,
    }
    assert set(observation["synthetic_scale"]) == {"100k"}
    assert observation["synthetic_scale"]["100k"]["game_count"] == 100_000
