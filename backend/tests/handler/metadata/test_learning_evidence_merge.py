"""Direct cache-token contracts for merged community learning evidence."""

from types import SimpleNamespace

from handler.metadata.learning.evidence_merge import (
    LearningEvidenceMerger,
    MergedEvidenceSnapshot,
)
from handler.metadata.learning.features import community_context_matches
from handler.metadata.learning.scan_decision import ScanDecisionResolver


def test_generation_and_lifecycle_versions_have_a_deterministic_typed_order():
    """A lifecycle marker has no generation ID, but must still invalidate safely."""
    versions = {
        (7, 12, "2026-12-26T10:00:00+00:00"),
        (None, 13, None),
        (3, 8, None),
    }

    ordered = tuple(
        sorted(versions, key=LearningEvidenceMerger._community_version_sort_key)
    )

    assert ordered == (
        (3, 8, None),
        (7, 12, "2026-12-26T10:00:00+00:00"),
        (None, 13, None),
    )


def test_lifecycle_marker_changes_the_merged_evidence_cache_token():
    """Activation, rollback, and withdrawal cannot reuse a stale decision."""
    before = MergedEvidenceSnapshot(
        personal_derived_state_version=159,
        community_generations=((7, 12, None), (None, 12, None)),
        community_exact_references=(),
        community_exact_reason="no_exact_community_reference",
        community_exact_tokens=(),
        evidence=(),
    )
    after = MergedEvidenceSnapshot(
        personal_derived_state_version=159,
        community_generations=((7, 13, None), (None, 13, None)),
        community_exact_references=(),
        community_exact_reason="no_exact_community_reference",
        community_exact_tokens=(),
        evidence=(),
    )

    assert before.cache_token != after.cache_token


def test_packed_schema_two_context_uses_scan_grammar_and_keeps_guards():
    assert community_context_matches(
        "Addams Family The (Germany)-d1sk",
        {"title": "Addams Family The (Germany)-d1sk"},
    ) == (True, "community_context_match")
    assert community_context_matches(
        "Addams Family The (Germany)-d1sk",
        {"title": "Addams Family The (Germany)-d1sk", "region": "usa"},
    ) == (False, "invalid_community_context")


def test_exact_community_references_keep_one_target_per_provider():
    targets, reason = ScanDecisionResolver._community_exact_targets(
        (
            SimpleNamespace(provider_namespace="igdb", provider_id="14208"),
            SimpleNamespace(provider_namespace="screenscraper", provider_id="3054"),
        ),
        "community_exact_reference",
    )

    assert reason is None
    assert tuple((target.provider, target.provider_id) for target in targets) == (
        ("igdb", "14208"),
        ("screenscraper", "3054"),
    )
