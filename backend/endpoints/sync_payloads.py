"""Request payloads for save synchronization."""

from datetime import datetime

from pydantic import Field, model_validator

from endpoints.responses.base import BaseModel


class ClientSaveState(BaseModel):
    rom_id: int = Field(description="ID of the ROM this save belongs to.")
    file_name: str = Field(description="Name of the save file on the client.")
    slot: str | None = Field(
        default=None,
        description=(
            "Save slot name. Saves are paired between client and server on "
            "(rom_id, slot), so provide a stable slot name (e.g. 'autosave') to "
            "keep a save in sync across negotiations. A null slot is treated as "
            "an archival, manual-upload save: it is never paired with slotted "
            "server saves, so a null-slot client save always negotiates as an "
            "'upload' even when an identical file already exists on the server "
            "under a slot."
        ),
    )
    emulator: str | None = Field(
        default=None, description="Emulator that produced the save, if known."
    )
    content_hash: str | None = Field(
        default=None,
        description="Hash of the save contents, used to detect identical saves.",
    )
    updated_at: datetime = Field(
        description="Last-modified timestamp of the save on the client."
    )
    file_size_bytes: int = Field(description="Size of the save file in bytes.")


class SyncNegotiatePayload(BaseModel):
    device_id: str | None = Field(
        default=None,
        description=(
            "ID of the syncing device. Optional when the request uses a "
            "device-bound client token, in which case the device is inferred "
            "from the token."
        ),
    )
    saves: list[ClientSaveState] = Field(
        description="Current save state on the client."
    )


class SyncPlaySessionEntry(BaseModel):
    rom_id: int | None = None
    save_slot: str | None = None
    start_time: datetime
    end_time: datetime
    duration_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_times(self) -> "SyncPlaySessionEntry":
        self.start_time = self.start_time.replace(microsecond=0)
        self.end_time = self.end_time.replace(microsecond=0)
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class SyncCompletePayload(BaseModel):
    operations_completed: int = 0
    operations_failed: int = 0
    play_sessions: list[SyncPlaySessionEntry] | None = None
