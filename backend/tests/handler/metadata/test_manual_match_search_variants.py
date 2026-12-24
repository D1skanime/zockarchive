"""Direct contracts for bounded provider variants in manual matching."""

from unittest.mock import AsyncMock

from handler.metadata.manual_match_search_variants import (
    search_missing_provider_variants,
    search_title_variants,
)


async def test_missing_provider_uses_bounded_alias_and_reuses_native_id() -> None:
    igdb = AsyncMock(
        return_value=[
            {"igdb_id": 1028, "name": "The Legend of Zelda: Link's Awakening"},
            {"igdb_id": 1028, "name": "Duplicate provider result"},
        ]
    )
    screenscraper = AsyncMock(
        side_effect=[
            [],
            [{"ss_id": 2967, "name": "The Legend of Zelda: Link's Awakening"}],
        ]
    )
    launchbox = AsyncMock(return_value=[{"launchbox_id": 3193, "name": "Zelda"}])

    outcomes, failures = await search_missing_provider_variants(
        "The Legend of Zelda: Link's Awakening",
        {"igdb": igdb, "ss": screenscraper, "launchbox": launchbox},
        {"igdb": "igdb_id", "ss": "ss_id", "launchbox": "launchbox_id"},
        {"igdb": True, "ss": True, "launchbox": True},
    )

    assert [candidate["igdb_id"] for candidate in outcomes["igdb"].candidates] == [1028]
    assert outcomes["ss"].fallback_ids == frozenset({"2967"})
    assert outcomes["ss"].candidates[0]["ss_id"] == 2967
    assert failures == ()
    assert igdb.await_count == 1
    assert launchbox.await_count == 1
    assert screenscraper.await_count == 2
    assert screenscraper.await_args_list[1].args == (
        "Legend of Zelda: Link's Awakening",
    )


async def test_variant_search_rejects_remake_suffix_and_preserves_other_results() -> (
    None
):
    screenscraper = AsyncMock(
        side_effect=[
            [],
            [
                {"ss_id": 2968, "name": "The Legend of Zelda: Link's Awakening DX"},
                {"ss_id": 2967, "name": "The Legend of Zelda: Link's Awakening"},
            ],
        ]
    )
    unavailable_provider = AsyncMock(side_effect=RuntimeError("provider offline"))

    outcomes, failures = await search_missing_provider_variants(
        "The Legend of Zelda: Link's Awakening",
        {"ss": screenscraper, "igdb": unavailable_provider},
        {"ss": "ss_id", "igdb": "igdb_id"},
        {"ss": True, "igdb": True},
    )

    assert [candidate["ss_id"] for candidate in outcomes["ss"].candidates] == [2967]
    assert outcomes["igdb"].candidates == []
    assert failures == ("igdb",)
    assert unavailable_provider.await_count == 1


def test_title_variants_keep_edition_and_platform_tokens() -> None:
    variants = search_title_variants(
        "The Legend of Zelda: Link's Awakening DX",
        aliases=("The Legend of Zelda: Link’s Awakening DX (Game Boy Color)",),
    )

    assert variants[0] == "The Legend of Zelda: Link's Awakening DX"
    assert "Link's Awakening DX" in variants
    assert all("Link's Awakening" != variant for variant in variants)
    assert len(variants) <= 4
