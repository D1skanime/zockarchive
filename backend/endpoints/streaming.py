import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any

from fastapi import Body, HTTPException, Request
from fastapi.responses import JSONResponse

from config.config_manager import config_manager as cm
from decorators.auth import protected_route
from endpoints.streaming_broker import _broker_request as _broker_request
from endpoints.streaming_broker import _broker_request_safe as _broker_request_safe
from endpoints.streaming_broker import _broker_secret as _broker_secret
from endpoints.streaming_broker import _broker_url as _broker_url
from endpoints.streaming_broker import _call_broker as _broker_launch
from endpoints.streaming_broker import (
    _container_key,
)
from endpoints.streaming_broker import _derive_broker_host as _derive_broker_host
from endpoints.streaming_broker import (
    _load_state_broker,
    _mute_broker,
    _parse_host_url,
    _save_and_exit_broker,
    _save_state_broker,
    _stop_broker,
    _volume_broker,
)
from endpoints.streaming_capabilities import _MAX_LOAD_SLOT as _MAX_LOAD_SLOT
from endpoints.streaming_capabilities import _MAX_SAVE_SLOT as _MAX_SAVE_SLOT
from endpoints.streaming_capabilities import _NO_CAPABILITIES as _NO_CAPABILITIES
from endpoints.streaming_capabilities import (
    _PLATFORM_CAPABILITIES as _PLATFORM_CAPABILITIES,
)
from endpoints.streaming_capabilities import (
    PlatformCapabilities as PlatformCapabilities,
)
from endpoints.streaming_capabilities import (
    _assert_valid_slot,
    platform_capabilities,
)
from endpoints.streaming_requests import (
    ClaimSessionRequest,
    LoadStateRequest,
    MuteRequest,
    SaveAndExitRequest,
    SaveStateRequest,
    VolumeRequest,
)
from endpoints.streaming_sessions import (
    _SESSION_KEY_PREFIX,
    SESSION_DRAIN_SECONDS,
    SESSION_TTL_SECONDS,
    _assert_session_owner,
    _get_session,
    _refresh_session,
    _session_redis_key,
)
from endpoints.streaming_visibility import _session_name
from exceptions.storage_read import MappedReadError
from handler.auth.constants import Scope
from handler.auth.dependencies import assert_rom_visible
from handler.database import db_rom_handler, db_storage_handler
from handler.filesystem.storage_policy import StorageOperation
from handler.redis_handler import async_cache
from handler.storage.read_context import MappingReadContext
from models.user import Role
from utils.router import APIRouter

log = logging.getLogger("romm")

router = APIRouter(prefix="/streaming", tags=["streaming"])


def _call_broker(container: dict[str, Any], rom_path: str, rom_name: str) -> None:
    _broker_launch(
        container,
        rom_path,
        rom_name,
        broker_url=_broker_url,
        broker_request=_broker_request,
    )


def _get_streaming_config() -> dict[str, Any]:
    """Extract streaming config from the parsed Config object"""
    cfg = cm.get_config()

    return {"enabled": cfg.STREAMING_ENABLED, "containers": cfg.STREAMING_CONTAINERS}


def _container_for_platform(platform: str) -> dict[str, Any] | None:
    cfg = _get_streaming_config()
    if not cfg.get("enabled", False):
        return None
    lower = platform.lower()
    for entry in cfg.get("containers", []):
        if not isinstance(entry, dict):
            continue
        # An entry needs both a platform and a scheme-bearing host.
        # Skipping a malformed entry here means claim / control routes raise
        # a clean 404 instead of a 500 on container["host"].
        if entry.get("platform", "").lower() != lower:
            continue
        if not _parse_host_url(entry.get("host", "")):
            log.warning(
                "container for platform '%s' missing a scheme-bearing "
                "host, skipping: %s",
                platform,
                entry,
            )
            continue
        return entry
    return None


async def _resolve_owned_session(
    platform: str, request: Request
) -> tuple[dict[str, Any], str, dict[str, Any]]:
    """Resolve a container and its active session, enforcing ownership."""
    container = _container_for_platform(platform)
    if container is None:
        raise HTTPException(
            status_code=404,
            detail=f"No streaming container configured for platform '{platform}'",
        )
    session_key = _container_key(container)
    session = await _get_session(session_key)
    if session is None:
        raise HTTPException(
            status_code=404, detail=f"No active session for platform '{platform}'"
        )
    _assert_session_owner(session, request)
    return container, session_key, session


# Session mutations require ROMS_USER_WRITE so anonymous kiosk users, who
# share one synthetic user, cannot control each other's sessions.


@protected_route(router.get, "/config", [Scope.ROMS_READ])
async def get_config(request: Request) -> JSONResponse:
    """Return streaming configuration to the frontend"""
    cfg = _get_streaming_config()

    safe_containers = []
    for c in cfg.get("containers", []):
        if not c.get("platform") or not c.get("host"):
            log.warning("container missing platform/host, skipping: %s", c)
            continue

        platform = c.get("platform", "")
        safe_containers.append(
            {
                "platform": platform,
                "host": c.get("host"),
                "label": c.get("label") or platform.upper(),
                # Ship slot capabilities so the frontend selector reads them
                # instead of keeping its own hardcoded per-platform copy.
                "capabilities": platform_capabilities(platform),
            }
        )

    return JSONResponse(
        {
            "enabled": cfg.get("enabled", False),
            "containers": safe_containers,
        }
    )


@protected_route(router.post, "/sessions", [Scope.ROMS_USER_WRITE])
async def claim_session(
    request: Request, req: Annotated[ClaimSessionRequest, Body()]
) -> JSONResponse:
    """
    Claim a streaming session and tell the broker to load the ROM.

    The ROM's filesystem path is derived server-side from its database row -
    the client only supplies a ROM id, never a path.
    Returns 404 if the ROM doesn't exist or no container serves its platform.
    Returns 409 if the container is already occupied.
    Returns 502/503 if the broker rejects the launch or is unreachable.
    """
    rom = db_rom_handler.get_rom(req.rom_id)
    if rom is None:
        raise HTTPException(status_code=404, detail="ROM not found")

    # A hidden ROM/platform must not be launchable via its id: enforce the same
    # visibility policy as the ROM detail/content endpoints before any broker
    # launch. Raises a 404 that masks the hidden ROM's existence.
    assert_rom_visible(request, rom, not_found_detail="ROM not found")

    container = _container_for_platform(rom.platform_slug)
    if container is None:
        raise HTTPException(
            status_code=404,
            detail=f"No streaming container configured for platform '{rom.platform_slug}'",
        )

    mapping = db_storage_handler.path_mapping(rom.platform_id, rom.full_path)
    context = MappingReadContext(mapping.id, mapping.version)
    parts = Path(rom.full_path).parts
    relative_path = Path(*parts[1:]).as_posix() if len(parts) > 1 else rom.fs_name
    try:
        access = context.open(StorageOperation.STREAM, relative_path)
        context.boundary()
    except MappedReadError as error:
        raise HTTPException(
            status_code=409,
            detail={"code": error.code, "state": error.safe_state},
        ) from None
    # The broker path is derived only after the exact STREAM identity is bound.
    rom_path = str(
        Path(mapping.storage_root.container_path, mapping.relative_path, relative_path)
    )
    rom_name = rom.name or rom.fs_name_no_ext

    session_key = _container_key(container)
    now = datetime.now(timezone.utc).isoformat()
    session = {
        "rom_id": rom.id,
        "rom_name": rom_name,
        "claimed_at": now,
        "user_id": request.user.id,
    }

    # SET NX is atomic: exactly one concurrent claim wins the key. The TTL
    # bounds how long an abandoned session (broker dead / backend crashed)
    # can hold the container; control calls refresh it while in active use.
    claimed = await async_cache.set(
        _session_redis_key(session_key),
        json.dumps(session),
        nx=True,
        ex=SESSION_TTL_SECONDS,
    )
    if not claimed:
        access.close()
        existing = await _get_session(session_key) or {}
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Session in use",
                "rom_name": _session_name(existing, request),
                "claimed_at": existing.get("claimed_at"),
            },
        )

    try:
        context.boundary()
        # Tell the broker to load the ROM, raises HTTPException on failure.
        # Wrapped in asyncio.to_thread because urllib is synchronous.
        await asyncio.to_thread(_call_broker, container, rom_path, rom_name)
    except Exception:
        # Launch failed, free the claim so the container isn't wedged.
        await async_cache.delete(_session_redis_key(session_key))
        raise
    finally:
        access.close()
    log.info("session claimed, platform=%s rom=%s", rom.platform_slug, rom_name)

    return JSONResponse(
        {
            "platform": rom.platform_slug,
            "host": container.get("host", ""),
            "label": container.get("label", rom.platform_slug.upper()),
            "rom_name": rom_name,
            "claimed_at": now,
        }
    )


@protected_route(
    router.post, "/sessions/{platform}/save-and-exit", [Scope.ROMS_USER_WRITE]
)
async def save_and_exit_session(
    request: Request, platform: str, req: Annotated[SaveAndExitRequest, Body()]
) -> JSONResponse:
    """
    Save game state then release the session.
    wait=true (default): blocks until broker confirms save+kill complete.
    wait=false: broker fires save+kill in background, returns immediately.
    """
    container, session_key, _ = await _resolve_owned_session(platform, request)

    saved = await asyncio.to_thread(
        _save_and_exit_broker, container, slot=req.slot, wait=req.wait
    )

    if req.wait:
        # Broker confirmed the save+kill is done, the key can go now.
        await async_cache.delete(_session_redis_key(session_key))
    else:
        # Keep a JSON drain marker until the broker finishes stopping, so a
        # concurrent claim cannot launch over an in-flight save.
        await async_cache.set(
            _session_redis_key(session_key),
            json.dumps({"draining": True}),
            ex=SESSION_DRAIN_SECONDS,
        )
    log.info("save-and-exit, platform=%s saved=%s", platform, saved)
    return JSONResponse({"status": "ok", "saved": saved, "platform": platform})


@protected_route(router.post, "/sessions/{platform}/volume", [Scope.ROMS_USER_WRITE])
async def set_volume(
    request: Request, platform: str, req: Annotated[VolumeRequest, Body()]
) -> JSONResponse:
    """Set emulator audio volume (0-100)."""
    container, session_key, _ = await _resolve_owned_session(platform, request)

    ok = await asyncio.to_thread(_volume_broker, container, req.level)
    if not ok:
        raise HTTPException(status_code=502, detail="Broker failed to set volume")

    await _refresh_session(session_key)
    return JSONResponse({"status": "ok", "level": req.level, "platform": platform})


@protected_route(router.post, "/sessions/{platform}/mute", [Scope.ROMS_USER_WRITE])
async def set_mute(
    request: Request, platform: str, req: Annotated[MuteRequest, Body()]
) -> JSONResponse:
    """Toggle or explicitly set mute state. Omit body to toggle."""
    container, session_key, _ = await _resolve_owned_session(platform, request)

    confirmed = await asyncio.to_thread(_mute_broker, container, req.mute)
    if confirmed is None:
        raise HTTPException(status_code=502, detail="Broker failed to set mute state")

    await _refresh_session(session_key)
    return JSONResponse({"status": "ok", "mute": confirmed, "platform": platform})


@protected_route(
    router.post, "/sessions/{platform}/save-state", [Scope.ROMS_USER_WRITE]
)
async def save_state(
    request: Request, platform: str, req: Annotated[SaveStateRequest, Body()]
) -> JSONResponse:
    """Save game state to a manual slot without stopping the emulator."""
    container, session_key, _ = await _resolve_owned_session(platform, request)
    _assert_valid_slot(platform, req.slot, allow_autosave=False)

    ok = await asyncio.to_thread(_save_state_broker, container, req.slot)
    if not ok:
        raise HTTPException(status_code=502, detail="Broker failed to save state")

    await _refresh_session(session_key)
    return JSONResponse({"status": "saving", "slot": req.slot, "platform": platform})


@protected_route(
    router.post, "/sessions/{platform}/load-state", [Scope.ROMS_USER_WRITE]
)
async def load_state(
    request: Request, platform: str, req: Annotated[LoadStateRequest, Body()]
) -> JSONResponse:
    """Load game state from a manual slot or the platform's autosave slot."""
    container, session_key, _ = await _resolve_owned_session(platform, request)
    _assert_valid_slot(platform, req.slot, allow_autosave=True)

    ok = await asyncio.to_thread(_load_state_broker, container, req.slot)
    if not ok:
        raise HTTPException(status_code=502, detail="Broker failed to load state")

    await _refresh_session(session_key)
    return JSONResponse(
        {"status": "ok", "loaded": True, "slot": req.slot, "platform": platform}
    )


@protected_route(router.delete, "/sessions/{platform}", [Scope.ROMS_USER_WRITE])
async def release_session(request: Request, platform: str) -> JSONResponse:
    """Release a session and tell the broker to stop the emulator."""
    container = _container_for_platform(platform)
    if container is None:
        # Streaming disabled or platform unconfigured, nothing to release.
        return JSONResponse({"status": "not_found", "platform": platform})

    session_key = _container_key(container)
    session = await _get_session(session_key)
    if session is None:
        return JSONResponse({"status": "not_found", "platform": platform})

    _assert_session_owner(session, request)
    await async_cache.delete(_session_redis_key(session_key))

    # Best-effort stop, don't block the user on broker errors.
    await asyncio.to_thread(_stop_broker, container)

    log.info("session released, platform=%s", platform)
    return JSONResponse({"status": "released", "platform": platform})


@protected_route(router.get, "/sessions", [Scope.ROMS_READ])
async def list_sessions(request: Request) -> JSONResponse:
    """Admin debug view, active sessions keyed by broker URL."""
    if request.user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Forbidden")

    sessions: dict[str, Any] = {}
    async for key in async_cache.scan_iter(match=f"{_SESSION_KEY_PREFIX}*"):
        raw = await async_cache.get(key)
        if raw is None:
            continue
        try:
            s = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            continue
        # scan_iter yields bytes unless the client decodes responses.
        key_str = key.decode() if isinstance(key, bytes) else key
        sessions[key_str.removeprefix(_SESSION_KEY_PREFIX)] = {
            "rom_name": _session_name(s, request),
            "claimed_at": s.get("claimed_at"),
            "user_id": s.get("user_id"),
        }
    return JSONResponse(sessions)


@protected_route(router.delete, "/sessions", [Scope.ROMS_USER_WRITE])
async def force_release_all(request: Request) -> JSONResponse:
    """Force-release all active sessions."""
    if request.user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Map container keys back to configs so each broker can be told to stop -
    # deleting only the Redis keys would leave the games running.
    containers_by_key = {
        _container_key(c): c
        for c in _get_streaming_config().get("containers", [])
        if isinstance(c, dict)
    }

    released = []
    async for key in async_cache.scan_iter(match=f"{_SESSION_KEY_PREFIX}*"):
        await async_cache.delete(key)
        # scan_iter yields bytes unless the client decodes responses.
        key_str = key.decode() if isinstance(key, bytes) else key
        container_key = key_str.removeprefix(_SESSION_KEY_PREFIX)
        container = containers_by_key.get(container_key)
        if container is not None:
            # Best-effort stop; a broker error must not abort the sweep.
            await asyncio.to_thread(_stop_broker, container)
        released.append(container_key)
    log.info("all sessions force-released by admin, %s", released)
    return JSONResponse({"status": "released", "platforms": released})
