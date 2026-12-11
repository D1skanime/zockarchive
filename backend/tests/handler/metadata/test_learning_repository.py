"""Accepted lifecycle contracts for local manual metadata learning."""

import pytest
from sqlalchemy import select

from handler.database import db_rom_handler
from handler.database.base_handler import sync_session
from handler.metadata.learning.features import (
    extract_features,
    has_dominating_candidate_evidence,
    normalized_context,
    original_source_context,
)
from handler.metadata.learning.ranker import LocalLearningRanker, TrainingExample
from handler.metadata.learning.repository import (
    LearningEvidence,
    MetadataLearningRepository,
)
from models.metadata_learning import (
    MetadataLearningEvent,
    MetadataLearningEventKind,
    MetadataLearningLink,
    MetadataLearningModelState,
)
from models.rom import Rom


@pytest.fixture(autouse=True)
def clear_learning_state():
    """Keep the global derived learning state isolated between repository cases."""
    with sync_session.begin() as session:
        session.query(MetadataLearningLink).delete(synchronize_session=False)
        session.query(MetadataLearningEvent).delete(synchronize_session=False)
        session.query(MetadataLearningModelState).delete(synchronize_session=False)


def _evidence(rom: Rom, key: str, target_id: str = "9105") -> LearningEvidence:
    source = original_source_context(rom.fs_name, rom.fs_name_no_tags)
    return LearningEvidence(
        idempotency_key=key,
        platform_id=rom.platform_id,
        rom_id=rom.id,
        source_name=source,
        source_context=source,
        target_provider="launchbox",
        target_id=target_id,
        candidates={},
        features={
            "chosen_features": extract_features(source, "Retract Target").as_dict()
        },
    )


def _historical_confirmation(
    rom: Rom, key: str, target_id: str = "9105"
) -> MetadataLearningEvent:
    source = original_source_context(rom.fs_name, rom.fs_name_no_tags)
    return MetadataLearningEvent(
        idempotency_key=key,
        kind=MetadataLearningEventKind.CONFIRM,
        platform_id=rom.platform_id,
        rom_id=rom.id,
        source_name=source,
        source_context=normalized_context(source),
        target_provider="launchbox",
        target_id=target_id,
        candidates={},
        features={
            "chosen_features": extract_features(source, "Retract Target").as_dict()
        },
        model_version=LocalLearningRanker.version,
    )


def _other_rom(rom: Rom) -> Rom:
    return db_rom_handler.add_rom(
        Rom(
            platform_id=rom.platform_id,
            name="other_learning_rom",
            slug="other_learning_rom",
            fs_name="retract target.rom",
            fs_name_no_tags="retract target",
            fs_name_no_ext="retract target",
            fs_extension="rom",
            fs_path="test_platform/roms",
        )
    )


def test_repeated_manual_confirmation_is_one_active_training_example(rom):
    repository = MetadataLearningRepository()
    first = repository.record_confirmation(_evidence(rom, "first-confirmation"))
    repeated = repository.record_confirmation(_evidence(rom, "repeat-confirmation"))

    assert repeated.id == first.id
    with sync_session() as session:
        active = list(
            session.scalars(
                select(MetadataLearningEvent).where(
                    MetadataLearningEvent.rom_id == rom.id,
                    MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
                    MetadataLearningEvent.is_active.is_(True),
                )
            )
        )
        state = session.get(MetadataLearningModelState, "global")

    assert [event.id for event in active] == [first.id]
    assert state.active_event_count == 1
    link = repository.exact_link(
        platform_id=rom.platform_id,
        source_context=rom.fs_name,
    )
    assert (link.provider, link.provider_id) == ("launchbox", "9105")


def test_unmatch_retracts_historical_duplicates_without_touching_other_rom(rom):
    repository = MetadataLearningRepository()
    other_rom = _other_rom(rom)
    first = _historical_confirmation(rom, "legacy-confirmation-one")
    duplicate = _historical_confirmation(rom, "legacy-confirmation-two")
    foreign = _historical_confirmation(other_rom, "other-rom-confirmation")
    with sync_session.begin() as session:
        session.add_all((first, duplicate, foreign))

    repository.retract_context(
        platform_id=rom.platform_id,
        rom_id=rom.id,
        source_context=rom.fs_name,
        idempotency_key="unmatch-duplicate-group",
    )

    with sync_session() as session:
        events = {
            event.id: event
            for event in session.scalars(
                select(MetadataLearningEvent).where(
                    MetadataLearningEvent.id.in_((first.id, duplicate.id, foreign.id))
                )
            )
        }
        retractions = list(
            session.scalars(
                select(MetadataLearningEvent).where(
                    MetadataLearningEvent.kind == MetadataLearningEventKind.RETRACT
                )
            )
        )
        state = session.get(MetadataLearningModelState, "global")
        link = session.scalar(select(MetadataLearningLink))

    assert not events[first.id].is_active
    assert not events[duplicate.id].is_active
    assert events[foreign.id].is_active
    assert {event.retracted_event_id for event in retractions} == {
        first.id,
        duplicate.id,
    }
    assert state.active_event_count == 1
    assert link.event_id == foreign.id


def test_settings_revocation_retracts_every_duplicate_for_the_visible_link(
    rom, admin_user
):
    repository = MetadataLearningRepository()
    first = _historical_confirmation(rom, "settings-confirmation-one")
    duplicate = _historical_confirmation(rom, "settings-confirmation-two")
    with sync_session.begin() as session:
        session.add_all((first, duplicate))
        session.flush()
        repository._rebuild(session)
        link = session.scalar(select(MetadataLearningLink))

    repository.retract_link(
        event_id=link.event_id,
        idempotency_key="settings-retract-link",
        actor_id=admin_user.id,
    )

    with sync_session() as session:
        active = list(
            session.scalars(
                select(MetadataLearningEvent).where(
                    MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
                    MetadataLearningEvent.rom_id == rom.id,
                    MetadataLearningEvent.is_active.is_(True),
                )
            )
        )
        retractions = list(
            session.scalars(
                select(MetadataLearningEvent).where(
                    MetadataLearningEvent.kind == MetadataLearningEventKind.RETRACT
                )
            )
        )
        state = session.get(MetadataLearningModelState, "global")
        link = session.scalar(select(MetadataLearningLink))

    assert active == []
    assert {event.retracted_event_id for event in retractions} == {
        first.id,
        duplicate.id,
    }
    assert state.active_event_count == 0
    assert link is None


def test_original_context_and_dominance_keep_compatible_alternative_open():
    source = original_source_context(
        "ZA-UAT Similar Link (USA) [NES]", "ZA-UAT Similar Link"
    )
    preferred = extract_features(source, "ZA-UAT Similar Link")
    alternative = extract_features(source, "ZA-UAT Similar Link II")

    assert source.endswith("[NES]")
    assert not has_dominating_candidate_evidence(preferred, [preferred, alternative])
    assert has_dominating_candidate_evidence(alternative, [preferred, alternative])


def test_original_context_keeps_sequel_and_serial_conflicts_open():
    source = original_source_context(
        "ZA-UAT Nova Quest II ZX-4100 (USA)", "ZA-UAT Nova Quest"
    )
    conflicting = extract_features(source, "ZA-UAT Nova Quest IV ZX-4200")

    outcome = LocalLearningRanker().score(conflicting, evidence_count=2)

    assert not conflicting.sequel_agrees
    assert not conflicting.serial_agrees
    assert outcome.level == "open"
    assert {"conflicting_sequel", "conflicting_serial"} <= set(outcome.reasons)


def test_active_links_are_bounded_and_exclude_hidden_source_roms(rom):
    repository = MetadataLearningRepository()
    first = repository.record_confirmation(_evidence(rom, "visible-link"))
    other_rom = _other_rom(rom)
    other_rom.fs_name = "other_learning_rom.rom"
    other_rom.fs_name_no_tags = "other learning rom"
    second = repository.record_confirmation(_evidence(other_rom, "hidden-link"))

    page = repository.active_links(limit=1, offset=0)
    visible_page = repository.active_links(
        limit=50,
        offset=0,
        hidden_rom_ids=frozenset({other_rom.id}),
    )

    assert page.total == 2
    assert len(page.items) == 1
    assert visible_page.total == 1
    assert [(link.event_id, link.source_rom_id) for link in visible_page.items] == [
        (first.id, rom.id)
    ]
    assert second.id != first.id


def test_explicit_opposing_labels_rank_an_unseen_similar_spelling():
    source = "Arcadia Quest (USA) [NES]"
    confirmed = extract_features(source, "Arcadia Quest")
    rejected = extract_features(source, "Arcadia Quest II")
    unseen_similar = extract_features(source, "Arcadia-Quest USA")

    ranker = LocalLearningRanker.fit(
        [
            TrainingExample(confirmed, True),
            TrainingExample(rejected, False),
        ]
    )
    outcome = ranker.score(unseen_similar, evidence_count=2)

    assert ranker.trained
    assert outcome.level == "suggestion"
    assert ranker.raw_score(unseen_similar) > ranker.raw_score(rejected)
