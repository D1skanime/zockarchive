import pytest

from handler.metadata.sony_serials import prepare_ps3_serial_title_term


@pytest.mark.parametrize(
    ("term", "provider", "platform_id", "expected"),
    [
        ("Uncharted Drakes Fortune BCES00065", "igdb", 9, "Uncharted Drakes Fortune"),
        ("Uncharted Drakes Fortune BCES-00065", "igdb", 9, "Uncharted Drakes Fortune"),
        ("Uncharted Drakes Fortune [bCeS00065]", "igdb", 9, "Uncharted Drakes Fortune"),
        ("BCUS-98115 Metal Gear", "moby", 81, "Metal Gear"),
        ("LittleBigPlanet BLUS30182", "screenscraper", 59, "LittleBigPlanet"),
    ],
)
def test_prepare_ps3_serial_title_term_removes_only_official_ps3_tokens(
    term: str, provider: str, platform_id: int, expected: str
) -> None:
    assert prepare_ps3_serial_title_term(term, provider, platform_id) == expected


@pytest.mark.parametrize(
    ("term", "provider", "platform_id"),
    [
        ("Final Fantasy XIII", "igdb", 9),
        ("F1 2023", "igdb", 9),
        ("Uncharted 2", "igdb", 9),
        ("Uncharted BCES00065", "igdb", 6),
        ("Uncharted TEST00065", "igdb", 9),
        ("Uncharted BCES000650", "igdb", 9),
        ("BCES00065", "igdb", 9),
    ],
)
def test_prepare_ps3_serial_title_term_preserves_non_matching_or_empty_terms(
    term: str, provider: str, platform_id: int
) -> None:
    assert prepare_ps3_serial_title_term(term, provider, platform_id) == term
