"""Accepted contracts for transferable learned provider queries."""

from handler.metadata.learning.evidence_merge import MergedEvidence
from handler.metadata.learning.features import (
    extract_features,
    has_candidate_identity_anchor,
)
from handler.metadata.learning.query_variants import supported_transformation


def _evidence(
    source_context: str, selected_title: str, independence_key: str
) -> MergedEvidence:
    return MergedEvidence(
        provider="launchbox",
        provider_id=independence_key,
        source_context=source_context,
        selected_title=selected_title,
        aliases=(),
        independence_key=independence_key,
        origin="personal",
    )


def _regional_marker_evidence() -> tuple[MergedEvidence, ...]:
    return (
        _evidence("Tetris (Germany)-d1sk", "Tetris", "personal:tetris"),
        _evidence(
            "Kirbys Dream Land (Germany)-d1sk",
            "Kirby's Dream Land",
            "personal:kirby",
        ),
    )


def test_regional_local_marker_transfers_to_unseen_regions_without_reusing_titles():
    evidence = _regional_marker_evidence()

    assert (
        supported_transformation(
            "Adventures of Lolo (Europe)-d1sk", "launchbox", evidence
        )
        == "adventures of lolo"
    )
    assert (
        supported_transformation("Aladdin (Europe)-d1sk", "launchbox", evidence)
        == "aladdin"
    )
    assert (
        supported_transformation("A-mazing Tater (USA)-d1sk", "launchbox", evidence)
        == "a mazing tater"
    )
    assert (
        supported_transformation("Alleyway (World)-d1sk", "launchbox", evidence)
        == "alleyway"
    )


def test_regional_marker_keeps_edition_serial_and_sequel_in_transformed_query():
    evidence = _regional_marker_evidence()

    transformed = supported_transformation(
        "Adventures of Lolo II Deluxe ZX-4100 (Europe)-d1sk", "launchbox", evidence
    )

    assert transformed == "adventures of lolo ii deluxe zx 4100"
    features = extract_features(
        "Adventures of Lolo II Deluxe ZX-4100 (Europe)-d1sk",
        "Adventures of Lolo IV ZX-4200",
    )
    assert not features.sequel_agrees
    assert not features.serial_agrees


def test_withdrawn_marker_evidence_leaves_the_original_query_unchanged():
    assert (
        supported_transformation("Adventures of Lolo (Europe)-d1sk", "launchbox", ())
        is None
    )


def test_title_anchor_allows_a_spelling_correction_but_not_a_shared_suffix():
    assert has_candidate_identity_anchor(
        "Dibalo.3.ripper.of.soul.zip",
        "Dibalo.3.ripper.of.soul.retail-disc.zip",
        "Diablo III: Reaper of Souls",
    )
    assert not has_candidate_identity_anchor(
        "Tetris (Germany)-d1sk",
        "V-rally (Germany)-d1sk",
        "V-rally",
    )
    assert not has_candidate_identity_anchor(
        "Mario (Germany)-d1sk",
        "Wario (Germany)-d1sk",
        "Wario",
    )
