"""ScreenScraper adapter contract for the exact-serial first phase."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from handler.metadata.ss_handler import PS3_SS_ID, SSHandler


@pytest.mark.asyncio
async def test_ps3_serial_only_does_not_issue_a_fuzzy_search_after_a_miss():
    handler = SSHandler()
    with (
        patch.object(handler, "is_enabled", return_value=True),
        patch.object(handler.ss_service, "get_game_info", AsyncMock(return_value=None)),
        patch.object(handler, "_search_rom", AsyncMock()) as search,
    ):
        result = await handler.get_rom(
            MagicMock(),
            "Regional title",
            PS3_SS_ID,
            ps3_title_id="BCES01693",
            ps3_serial_only=True,
        )

    assert result["ss_id"] is None
    search.assert_not_awaited()
