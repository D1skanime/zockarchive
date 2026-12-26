from __future__ import annotations

from typing import Any, cast

from unidecode import unidecode as uc

from adapters.services.screenscraper_types import SSGame
from models.rom import Rom

from .ss_descriptions import valid_ss_id
from .ss_metadata_mapping import SSRom, build_ss_game
from .ss_scan_state import _is_notgame


class SSMatchingMixin:
    async def get_matched_rom_by_id(
        self: Any, rom: Rom, ss_id: int, *, metadata_locale: str | None = None
    ) -> SSRom | None:
        if not self.is_enabled():
            return None

        game_rom = await self.get_rom_by_id(rom, ss_id, metadata_locale=metadata_locale)
        return game_rom if game_rom.get("ss_id", "") else None

    async def get_matched_roms_by_name(
        self: Any,
        rom: Rom,
        search_term: str,
        platform_ss_id: int | None,
        *,
        metadata_locale: str | None = None,
        descriptions_only: bool = False,
    ) -> list[SSRom]:
        if not self.is_enabled():
            return []

        if not platform_ss_id:
            return []

        matched_games = await self.ss_service.search_games(
            term=uc(search_term),
            system_id=platform_ss_id,
        )

        def _is_ss_region(game: SSGame) -> bool:
            return any(name.get("region") == "ss" for name in game.get("noms", []))

        return [
            build_ss_game(
                rom,
                cast(SSGame, game),
                metadata_locale=metadata_locale,
                descriptions_only=descriptions_only,
            )
            for game in matched_games
            if isinstance(game, dict)
            and valid_ss_id(game.get("id"))
            and not _is_notgame(cast(SSGame, game))
            and _is_ss_region(cast(SSGame, game))
        ]
