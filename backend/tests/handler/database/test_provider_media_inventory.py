"""Deterministic contracts for bounded provider-media admission."""

from types import SimpleNamespace
from typing import cast

from handler.database.provider_media_inventory import admit_provider_media_candidates
from models.rom import RomOwnedMedia, RomOwnedMediaRole


def _key(provider: str, value: int, role: RomOwnedMediaRole):
    return (provider, f"{role.value}-{value}", role)


def test_admission_selects_beyond_first_ten_without_cross_role_capacity() -> None:
    cover = RomOwnedMediaRole.COVER
    artwork = RomOwnedMediaRole.ARTWORK
    covers = [_key("sgdb", value, cover) for value in range(810)]
    artworks = [_key("sgdb", value, artwork) for value in range(341)]

    selected_covers = admit_provider_media_candidates(
        24,
        cover,
        covers,
        {},
        b"fixed-seed",
        chooser=lambda candidate: (0 if candidate[1] == "cover-800" else 1).to_bytes(1),
    )
    selected_artworks = admit_provider_media_candidates(
        24,
        artwork,
        artworks,
        {},
        b"fixed-seed",
        chooser=lambda candidate: int(candidate[1].split("-")[1]).to_bytes(2),
    )

    assert len(selected_covers) == 10
    assert _key("sgdb", 800, cover) in selected_covers
    assert len(selected_artworks) == 10
    assert all(candidate[2] is artwork for candidate in selected_artworks)


def test_admission_deduplicates_and_keeps_existing_rows_stable() -> None:
    role = RomOwnedMediaRole.LOGO
    retained = _key("igdb", 1, role)
    candidates = [
        retained,
        retained,
        *(_key("sgdb", value, role) for value in range(2, 20)),
    ]
    active = {retained: cast(RomOwnedMedia, SimpleNamespace(id=1))}

    selected = admit_provider_media_candidates(
        24,
        role,
        candidates,
        active,
        b"fixed-seed",
        chooser=lambda candidate: int(candidate[1].split("-")[1]).to_bytes(2),
    )

    assert retained not in selected
    assert len(selected) == 9
    assert selected == {_key("sgdb", value, role) for value in range(2, 11)}


def test_over_capacity_retained_inventory_admits_nothing_and_is_not_mutated() -> None:
    role = RomOwnedMediaRole.ARTWORK
    active = {
        _key("retained", value, role): cast(RomOwnedMedia, SimpleNamespace(id=value))
        for value in range(12)
    }
    before = dict(active)

    selected = admit_provider_media_candidates(
        24,
        role,
        [_key("sgdb", value, role) for value in range(100, 120)],
        active,
        b"fixed-seed",
    )

    assert selected == set()
    assert active == before
