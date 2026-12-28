"""Direct regression tests for the Phase 89 Live-UAT smoke contracts."""

from __future__ import annotations

import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

harness = importlib.import_module("phase89_isolated_profile_harness")
profile = importlib.import_module("phase89_learning_service_profile")
profile_keys = importlib.import_module("phase89_profile_keys")
smoke_cases = profile_keys.smoke_cases
source_context = profile_keys.source_context


class Repository:
    """Small direct substitute that exposes observed projection counts."""

    def __init__(self, exact_links: int, candidates: int) -> None:
        self.exact_links_result = [object()] * exact_links
        self.candidates_result = [object()] * candidates
        self.calls: list[tuple[str, int, str, int | None]] = []

    def exact_links(self, *, platform_id: int, source_context: str) -> list[object]:
        self.calls.append(("exact_links", platform_id, source_context, None))
        return self.exact_links_result

    def candidates(
        self, *, platform_id: int, source_context: str, limit: int
    ) -> list[object]:
        self.calls.append(("candidates", platform_id, source_context, limit))
        return self.candidates_result


def decision(level: str, target_present: bool) -> SimpleNamespace:
    return SimpleNamespace(
        level=SimpleNamespace(value=level),
        target=object() if target_present else None,
        reasons=("observed",),
    )


class AcceptedSmokeContractTests(unittest.TestCase):
    def test_observed_contracts_cover_exact_candidate_retraction_and_miss(self):
        observations = {
            "exact_hit": (3, decision("exact", True), Repository(1, 0)),
            "candidate_hit": (4, decision("open", False), Repository(0, 2)),
            "retracted": (0, decision("open", False), Repository(0, 0)),
            "miss": (23, decision("open", False), Repository(0, 0)),
        }

        for name, (index, observed, repository) in observations.items():
            with self.subTest(case=name):
                result = profile.observe_smoke_case(
                    index=index,
                    decision=observed,
                    repository=repository,
                    platform_id=9,
                    source_context_value=source_context("smoke", index),
                )
                self.assertIsNotNone(result)
                assert result is not None
                case_name, actual = result
                self.assertEqual(case_name, name)
                self.assertTrue(actual["contract_satisfied"])
                self.assertEqual(actual["expected"], smoke_cases()[name])
                self.assertEqual(repository.calls[-1][-1], 24)

    def test_candidate_contract_rejects_an_exact_link_shortcut(self):
        result = profile.observe_smoke_case(
            index=4,
            decision=decision("open", False),
            repository=Repository(1, 2),
            platform_id=9,
            source_context_value=source_context("smoke", 4),
        )

        self.assertIsNotNone(result)
        assert result is not None
        _, actual = result
        self.assertFalse(actual["contract_satisfied"])
        self.assertEqual(actual["exact_links"], 1)

    def test_non_smoke_index_does_not_query_a_projection(self):
        repository = Repository(1, 1)

        self.assertIsNone(
            profile.observe_smoke_case(
                index=99,
                decision=decision("open", False),
                repository=repository,
                platform_id=9,
                source_context_value="phase89-smoke-unobserved",
            )
        )
        self.assertEqual(repository.calls, [])


class CapacityPreflightTests(unittest.TestCase):
    def test_100k_preflight_is_non_provisioning_when_measured_storage_is_short(self):
        fixture = {
            "scales": {
                "smoke": {key: 1 for key in harness.SEEDED_VOLUME_KEYS},
                "100k": {key: 2 for key in harness.SEEDED_VOLUME_KEYS},
            }
        }
        smoke_report = {
            "outcomes": {
                name: {
                    "status": "MEASURED",
                    "cleanup": "confirmed_absent",
                    "storage": {"data_bytes": 400, "index_bytes": 600},
                }
                for name in ("main_before", "branch_after")
            }
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = root / "smoke.json"
            manifest.write_text(json.dumps(smoke_report))

            result = harness._preflight(
                root=root,
                scale="100k",
                fixture=fixture,
                free=2_499,
                manifest=manifest,
            )
            report = json.loads((root / "phase89-harness-manifest.json").read_text())

        self.assertEqual(result, 2)
        self.assertEqual(report["status"], "PREFLIGHT")
        self.assertFalse(report["preflight"]["ready"])
        self.assertFalse(report["preflight"]["workload_started"])
        self.assertFalse(report["preflight"]["services_provisioned"])
        self.assertEqual(report["preflight"]["required_bytes"], 2_500)
