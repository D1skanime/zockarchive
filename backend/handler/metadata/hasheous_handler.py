import json
from datetime import datetime
from typing import Any, NotRequired, TypedDict

import httpx
import pydash
from fastapi import HTTPException, status

from config import DEV_MODE, HASHEOUS_API_ENABLED
from logger.logger import log
from models.rom import RomFile
from utils import get_version
from utils.context import ctx_httpx_client
from utils.provider_diagnostics import report_provider_fault

from .base_handler import BaseRom, MetadataHandler
from .base_handler import UniversalPlatformSlug as UPS
from .igdb_contracts import (
    IGDB_AGE_RATINGS,
    IGDBMetadata,
    IGDBMetadataPlatform,
)
from .ra_handler import RAMetadata
from .za_hasheous_platforms import HASHEOUS_PLATFORM_LIST


class HasheousMetadata(TypedDict):
    tosec_match: bool
    mame_arcade_match: bool
    mame_mess_match: bool
    nointro_match: bool
    redump_match: bool
    mame_redump_match: bool
    whdload_match: bool
    ra_match: bool
    fbneo_match: bool
    puredos_match: bool


class HasheousPlatform(TypedDict):
    slug: str
    hasheous_id: int | None
    name: NotRequired[str]
    igdb_id: NotRequired[int | None]
    tgdb_id: NotRequired[int | None]
    ra_id: NotRequired[int | None]


class HasheousRom(BaseRom):
    hasheous_id: int | None
    igdb_id: NotRequired[int | None]
    slug: NotRequired[str]
    igdb_metadata: NotRequired[IGDBMetadata]
    ra_id: NotRequired[int | None]
    ra_metadata: NotRequired[RAMetadata]
    tgdb_id: NotRequired[int | None]
    hasheous_metadata: NotRequired[HasheousMetadata]


ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG = {UPS.DC: ["bin", "chd", "cue"]}


def extract_metadata_from_igdb_rom(rom: dict[str, Any]) -> IGDBMetadata:
    return IGDBMetadata(
        {
            "youtube_video_id": (
                list(rom["videos"].values())[0]["video_id"]
                if rom.get("videos")
                else None
            ),
            "total_rating": str(round(rom.get("total_rating", 0.0), 2)),
            "aggregated_rating": str(round(rom.get("aggregated_rating", 0.0), 2)),
            "first_release_date": (
                int(
                    datetime.fromisoformat(
                        rom["first_release_date"].replace("Z", "+00:00")
                    ).timestamp()
                )
                if rom.get("first_release_date")
                else None
            ),
            "genres": pydash.map_(rom.get("genres", {}), "name"),
            "franchises": pydash.compact(
                [rom.get("franchise.name", None)]
                + pydash.map_(rom.get("franchises", {}), "name")
            ),
            "alternative_names": pydash.map_(rom.get("alternative_names", {}), "name"),
            "collections": pydash.map_(rom.get("collections", {}), "name"),
            "game_modes": pydash.map_(rom.get("game_modes", {}), "name"),
            "companies": pydash.compact(
                pydash.map_(rom.get("involved_companies", {}), "company.name")
            ),
            "platforms": [
                IGDBMetadataPlatform(igdb_id=p.get("id", ""), name=p.get("name", ""))
                for p in pydash.map_(rom.get("platforms", {}))
            ],
            "age_ratings": [
                IGDB_AGE_RATINGS[r]
                for r in pydash.map_(rom.get("age_ratings", {}), "rating_category")
                if r in IGDB_AGE_RATINGS
            ],
            "expansions": [],
            "dlcs": [],
            "ports": [],
            "remakes": [],
            "remasters": [],
            "similar_games": [],
            "expanded_games": [],
            # TODO: extract multiplayer modes and derive player count
            "multiplayer_modes": [],
            "player_count": "1",
        }
    )


class HasheousHandler(MetadataHandler):
    def __init__(self) -> None:
        self.BASE_URL = (
            "https://beta.hasheous.org/api/v1"
            if DEV_MODE
            else "https://hasheous.org/api/v1"
        )
        self.healthcheck_endpoint = f"{self.BASE_URL}/HealthCheck"
        self.platform_endpoint = f"{self.BASE_URL}/Lookup/Platforms"
        self.games_endpoint = f"{self.BASE_URL}/Lookup/ByHash"
        self.proxy_igdb_game_endpoint = f"{self.BASE_URL}/MetadataProxy/IGDB/Game"
        self.proxy_igdb_cover_endpoint = f"{self.BASE_URL}/MetadataProxy/IGDB/Cover"
        self.proxy_ra_game_endpoint = f"{self.BASE_URL}/MetadataProxy/RA/Game"
        self.app_api_key = (
            "UUvh9ef_CddMM4xXO1iqxl9FqEt764v33LU-UiGFc0P34odXjMP9M6MTeE4JZRxZ"
            if DEV_MODE
            else "JNoFBA-jEh4HbxuxEHM6MVzydKoAXs9eCcp2dvcg5LRCnpp312voiWmjuaIssSzS"
        )

    @classmethod
    def is_enabled(cls) -> bool:
        """Return whether this metadata handler is enabled."""
        return HASHEOUS_API_ENABLED

    async def heartbeat(self) -> bool:
        if not self.is_enabled():
            return False

        httpx_client = ctx_httpx_client.get()
        try:
            response = await httpx_client.get(self.healthcheck_endpoint)
            response.raise_for_status()
        except Exception as e:
            report_provider_fault(e)
            log.error("Error checking Hasheous API: %s", e)
            return False

        return bool(response)

    async def _request(
        self,
        url: str,
        method: str = "POST",
        params: dict | None = None,
        data: dict | list | None = None,
    ) -> dict:
        httpx_client = ctx_httpx_client.get()

        # Normalize method to uppercase
        method = method.upper()
        if method not in ["GET", "POST"]:
            raise ValueError(f"Unsupported HTTP method: {method}")

        try:
            log.debug(
                "API request: Method=%s, URL=%s, Params=%s, Data=%s",
                method,
                url,
                params,
                data,
            )

            # Prepare request kwargs
            request_kwargs: dict[str, Any] = {
                "url": url,
                "params": params,
                "headers": {
                    "Content-Type": "application/json-patch+json",
                    "User-Agent": f"RomM/{get_version()}",
                    "X-Client-API-Key": self.app_api_key,
                },
                "timeout": 120,
            }

            # Add method-specific parameters
            if method == "POST":
                request_kwargs["json"] = data

            res = await httpx_client.request(method, **request_kwargs)
            res.raise_for_status()
            return res.json()
        except httpx.HTTPStatusError as exc:
            # Check if its a 404 error
            report_provider_fault(exc)
            if exc.response.status_code == status.HTTP_404_NOT_FOUND:
                log.debug("Game not found in Hasheous API")
                return {}

            log.error(
                "Hasheous API returned an error: %s %s",
                exc.response.status_code,
                exc.response.text,
            )
            pass
        except httpx.NetworkError as exc:
            report_provider_fault(exc)
            log.critical("Connection error: can't connect to Hasheous")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Can't connect to Hasheous, check your internet connection",
            ) from exc
        except json.decoder.JSONDecodeError as exc:
            # Log the error and return an empty dict if the response is not valid JSON
            report_provider_fault(exc)
            log.error(exc)
            return {}
        except httpx.TimeoutException as error:
            report_provider_fault(error)
            pass

        return {}

    def get_platform(self, slug: str) -> HasheousPlatform:
        if slug not in HASHEOUS_PLATFORM_LIST:
            return HasheousPlatform(hasheous_id=None, slug=slug)

        platform = HASHEOUS_PLATFORM_LIST[UPS(slug)]
        return HasheousPlatform(
            hasheous_id=platform["id"],
            slug=slug,
            name=platform["name"],
            igdb_id=platform["igdb_id"],
            tgdb_id=platform["tgdb_id"],
            ra_id=platform["ra_id"],
        )

    async def lookup_rom(
        self, platform_slug: str, files: list[RomFile]
    ) -> tuple[HasheousRom, bool]:
        """Identify a ROM by its file hashes.

        Returns a HasheousRom with the matched IDs, or an empty match if the
        lookup fails. The lookup is best-effort and never raises to the caller,
        so an unreachable Hasheous can't abort a scan.

        The second value tells the two empty matches apart: True means Hasheous
        answered and knows nothing about these hashes, False means we never got
        an answer (disabled, no hashes to send, or the request failed). Only the
        former is safe to treat as "this ROM is not in any database".
        """
        fallback_rom = HasheousRom(
            hasheous_id=None, igdb_id=None, tgdb_id=None, ra_id=None
        )

        if not self.is_enabled():
            return fallback_rom, False

        filtered_files = [
            file
            for file in files
            if file.file_size_bytes > 0
            and file.is_top_level
            and (
                UPS(platform_slug) not in ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG
                or file.file_extension
                in ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG[UPS(platform_slug)]
            )
        ]

        # The lookup endpoint accepts the hashes of all top-level files, which
        # increases the accuracy of metadata lookups by letting Hasheous match
        # against any of them.
        data: list[dict] = []
        for file in filtered_files:
            file_hashes: dict[str, str | None]
            if file.chd_sha1_hash:
                # CHD files are indexed by disc-data SHA1 only
                # Raw file MD5/CRC are hashes of the container and won't match
                file_hashes = {"shA1": file.chd_sha1_hash}
            else:
                file_hashes = {
                    "mD5": file.md5_hash,
                    "shA1": file.sha1_hash,
                    "crc": file.crc_hash,
                }

            # Drop empty hashes and skip files that have none.
            file_hashes = {key: value for key, value in file_hashes.items() if value}
            if file_hashes:
                data.append(file_hashes)

        if not data:
            log.warning(
                "No hashes provided for Hasheous lookup. "
                "At least one of md5, sha1, or crc is required."
            )
            return fallback_rom, False

        try:
            hasheous_game = await self._request(
                self.games_endpoint,
                params={
                    "returnAllSources": "true",
                    "returnFields": "Signatures, Metadata, Attributes",
                },
                data=data,
            )
        except Exception as exc:
            report_provider_fault(exc)
            log.error("Hasheous hash lookup failed, skipping: %s", exc)
            return fallback_rom, False

        if not hasheous_game:
            return fallback_rom, True

        metadata = hasheous_game.get("metadata", [])
        attributes = hasheous_game.get("attributes", [])
        signatures = hasheous_game.get("signatures", {}).keys()

        igdb_id = None
        tgdb_id = None
        ra_id = None

        for meta in metadata:
            if meta["source"] == "IGDB":
                try:
                    # TEMP: Hasheous is slowly replacing slugs with IDs
                    igdb_id = int(meta["immutableId"])
                except (ValueError, TypeError):
                    log.debug(
                        f"Found an IGDB slug instead of an ID: {meta['immutableId']}"
                    )
                    pass
            elif meta["source"] == "TheGamesDB":
                tgdb_id = meta["immutableId"]
            elif meta["source"] == "RetroAchievements":
                ra_id = meta["immutableId"]

        url_cover = ""
        for attr in attributes:
            if attr["attributeName"] == "Logo":
                url_cover = f"https://hasheous.org{attr['link']}"
                break

        return (
            HasheousRom(
                hasheous_id=hasheous_game["id"],
                name=hasheous_game.get("name", ""),
                igdb_id=int(igdb_id) if igdb_id else None,
                tgdb_id=int(tgdb_id) if tgdb_id else None,
                ra_id=int(ra_id) if ra_id else None,
                url_cover=url_cover,
                # Keys are Hasheous' SignatureSourceType names, spelled exactly
                # as its API returns them.
                hasheous_metadata=HasheousMetadata(
                    tosec_match="TOSEC" in signatures,
                    mame_arcade_match="MAMEArcade" in signatures,
                    mame_mess_match="MAMEMess" in signatures,
                    nointro_match="NoIntros" in signatures,
                    redump_match="Redump" in signatures,
                    mame_redump_match="MAMERedump" in signatures,
                    whdload_match="WHDLoad" in signatures,
                    ra_match="RetroAchievements" in signatures,
                    fbneo_match="FBNeo" in signatures,
                    puredos_match="PureDOSDAT" in signatures,
                ),
            ),
            True,
        )

    async def get_igdb_game(self, hasheous_rom: HasheousRom) -> HasheousRom:
        if not self.is_enabled():
            return hasheous_rom

        igdb_id = hasheous_rom.get("igdb_id", None)

        if igdb_id is None:
            log.info("No IGDB ID provided for Hasheous IGDB game lookup.")
            return hasheous_rom

        igdb_game = await self._request(
            self.proxy_igdb_game_endpoint,
            params={
                "Id": igdb_id,
                "expandColumns": "age_ratings, alternative_names, collections, cover, dlcs, expanded_games, franchise, franchises, game_modes, genres, involved_companies, platforms, ports, remakes, screenshots, similar_games, videos",
            },
            method="GET",
        )

        if not igdb_game:
            log.debug(f"No Hasheous game found for IGDB ID {igdb_id}.")
            return hasheous_rom

        return HasheousRom(
            {
                **hasheous_rom,
                "slug": igdb_game.get("slug") or hasheous_rom.get("slug") or "",
                "name": igdb_game.get("name") or hasheous_rom.get("name") or "",
                "summary": igdb_game.get("summary", ""),
                "url_cover": self.normalize_cover_url(
                    pydash.get(igdb_game, "cover.url", "")
                ).replace("t_thumb", "t_1080p")
                or hasheous_rom.get("url_cover", ""),
                "url_screenshots": [
                    self.normalize_cover_url(s.get("url", "")).replace(
                        "t_thumb", "t_720p"
                    )
                    for s in pydash.get(igdb_game, "screenshots", {}).values()
                ]
                or hasheous_rom.get("url_screenshots", []),
                "igdb_metadata": extract_metadata_from_igdb_rom(igdb_game),
            }
        )

    async def get_ra_game(self, hasheous_rom: HasheousRom) -> HasheousRom:
        if not self.is_enabled():
            return hasheous_rom

        ra_id = hasheous_rom.get("ra_id", None)

        if ra_id is None:
            log.info("No RA ID provided for Hasheous RA game lookup.")
            return hasheous_rom

        ra_game = await self._request(
            self.proxy_ra_game_endpoint,
            params={"Id": ra_id},
            method="GET",
        )

        if not ra_game:
            log.debug(f"No Hasheous game found for RA ID {ra_id}.")
            return hasheous_rom

        return hasheous_rom
