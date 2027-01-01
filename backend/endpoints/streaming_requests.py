"""Validated request payloads for streaming session controls."""

from typing import Annotated

from pydantic import BaseModel, Field

from endpoints.streaming_capabilities import _MAX_LOAD_SLOT, _MAX_SAVE_SLOT


class ClaimSessionRequest(BaseModel):
    rom_id: Annotated[int, Field(ge=1)]


class SaveAndExitRequest(BaseModel):
    slot: Annotated[int, Field(ge=0, le=10)] = 0
    wait: bool = True


class VolumeRequest(BaseModel):
    level: Annotated[int, Field(ge=0, le=100)]


class MuteRequest(BaseModel):
    mute: bool | None = None  # None = toggle, True/False = explicit set


class SaveStateRequest(BaseModel):
    # Coarse union bound; the route validates the exact per-platform ceiling
    # against _PLATFORM_CAPABILITIES.
    slot: Annotated[int, Field(ge=1, le=_MAX_SAVE_SLOT)] = 1


class LoadStateRequest(BaseModel):
    # Coarse union bound (widest is the autosave slot); the route validates the
    # exact per-platform ceiling against _PLATFORM_CAPABILITIES.
    slot: Annotated[int, Field(ge=1, le=_MAX_LOAD_SLOT)] = 1
