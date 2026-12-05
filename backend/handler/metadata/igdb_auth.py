"""Twitch client-credentials authentication for the IGDB service."""

import httpx
from fastapi import status

from config import IGDB_CLIENT_ID, IGDB_CLIENT_SECRET, IS_PYTEST_RUN
from handler.redis_handler import async_cache
from logger.logger import log
from utils.context import ctx_httpx_client

from .base_handler import MetadataHandler


class TwitchAuth(MetadataHandler):
    def __init__(self) -> None:
        self.BASE_URL = "https://id.twitch.tv/oauth2/token"
        self.params = {
            "client_id": IGDB_CLIENT_ID,
            "client_secret": IGDB_CLIENT_SECRET,
            "grant_type": "client_credentials",
        }
        self.masked_params = self._mask_sensitive_values(self.params)
        self.timeout = 10

    @classmethod
    def is_enabled(cls) -> bool:
        return bool(IGDB_CLIENT_ID and IGDB_CLIENT_SECRET)

    async def _update_twitch_token(self) -> str:
        if not self.is_enabled():
            return ""
        try:
            log.debug(
                "API request: URL=%s, Params=%s, Timeout=%s",
                self.BASE_URL,
                self.masked_params,
                self.timeout,
            )
            response = await ctx_httpx_client.get().post(
                url=self.BASE_URL, params=self.params, timeout=self.timeout
            )
            if response.status_code == status.HTTP_400_BAD_REQUEST:
                log.critical("IGDB Error: Invalid IGDB_CLIENT_ID or IGDB_CLIENT_SECRET")
                return ""
            token = response.json().get("access_token", "")
            expires_in = response.json().get("expires_in", 0)
        except httpx.NetworkError:
            log.critical("Can't connect to IGDB, check your internet connection.")
            return ""
        if not token or expires_in == 0:
            return ""
        await async_cache.set("romm:twitch_token", token, ex=expires_in - 10)
        log.info("Twitch token fetched!")
        return token

    async def get_oauth_token(self) -> str:
        if IS_PYTEST_RUN:
            return "test_token"
        if not self.is_enabled():
            return ""
        token = await async_cache.get("romm:twitch_token")
        if not token:
            log.info("Twitch token invalid: fetching a new one...")
            return await self._update_twitch_token()
        return token
