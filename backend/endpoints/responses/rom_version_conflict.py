from typing import Literal

from .base import BaseModel, UTCDatetime


class RomVersionConflictDetail(BaseModel):
    """Bounded evidence that a completed scan replaced one stale ROM version."""

    code: Literal["scan_replaced_version"]
    canonical_version: UTCDatetime
