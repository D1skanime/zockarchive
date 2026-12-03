"""Public universal platform enum assembled from immutable member partitions."""

from enum import StrEnum
from typing import TYPE_CHECKING

from .metadata_platform_values_a_m import PLATFORM_SLUG_MEMBERS_A_M
from .metadata_platform_values_n_z import PLATFORM_SLUG_MEMBERS_N_Z

if TYPE_CHECKING:
    from .metadata_platform_members_a_m import UniversalPlatformSlugMembersAM
    from .metadata_platform_members_n_z import UniversalPlatformSlugMembersNZ

    class UniversalPlatformSlug(
        UniversalPlatformSlugMembersAM, UniversalPlatformSlugMembersNZ, StrEnum
    ):
        """Static enum namespace derived from the runtime value partitions."""

else:
    # Runtime construction stays derived from the two ordered value partitions.
    UniversalPlatformSlug = StrEnum(
        "UniversalPlatformSlug",
        PLATFORM_SLUG_MEMBERS_A_M + PLATFORM_SLUG_MEMBERS_N_Z,
        module=__name__,
    )
