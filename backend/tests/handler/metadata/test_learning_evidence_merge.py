"""Direct cache-token contracts for merged community learning evidence."""

from handler.metadata.learning.evidence_merge import (
    LearningEvidenceMerger,
    MergedEvidenceSnapshot,
)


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
        evidence=(),
    )
    after = MergedEvidenceSnapshot(
        personal_derived_state_version=159,
        community_generations=((7, 13, None), (None, 13, None)),
        evidence=(),
    )

    assert before.cache_token != after.cache_token
