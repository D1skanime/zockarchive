"""Public universal platform enum assembled from immutable member partitions."""

from enum import StrEnum
from typing import Any

from .metadata_platform_values_a_m import PLATFORM_SLUG_MEMBERS_A_M
from .metadata_platform_values_n_z import PLATFORM_SLUG_MEMBERS_N_Z

UniversalPlatformSlug: Any = StrEnum(  # type: ignore[misc]
    "UniversalPlatformSlug",
    PLATFORM_SLUG_MEMBERS_A_M + PLATFORM_SLUG_MEMBERS_N_Z,
    module=__name__,
)
