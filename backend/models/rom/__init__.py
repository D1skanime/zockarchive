"""Compatibility exports for the ROM aggregate.

The package keeps the established ``models.rom`` import path while individual
ROM model families live in focused modules. Every ORM class has one
definition, so mapper registration and class identity remain stable.

Import order follows the real (non type-checking) dependencies between the
submodules: `_shared` has none, `_file`/`_owned_media`/`_social` only need
`_shared`, `_aggregate` needs `_file`, and `_metadata` needs `_aggregate`
(it builds `METADATA_SOURCE_COLUMNS` from real `Rom` columns). Every other
cross-class reference resolves through the SQLAlchemy declarative registry
by name, the same way `Rom` already relates to `Save`/`Screenshot`/`State`
in their own modules.
"""

import sys

_SUBMODULES = (
    "_shared",
    "_file",
    "_component",
    "_owned_media",
    "_social",
    "_aggregate",
    "_metadata",
)


def __getattr__(name: str):
    """Expose already-registered classes during a partial/circular import.

    `_component` imports `models.pc_component_owned_media_placement`, which
    reaches back into this package for `RomOwnedMediaSurface`. By that point
    `_shared` has already finished loading below, so this fallback should
    never actually trigger, but it keeps the package resilient to import
    order changes the same way the previous single-module facade did.
    """
    for submodule_name in _SUBMODULES:
        submodule = sys.modules.get(f"{__name__}.{submodule_name}")
        if submodule is not None and hasattr(submodule, name):
            return getattr(submodule, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


from ._aggregate import *  # noqa: F403, E402
from ._component import *  # noqa: F403, E402
from ._file import *  # noqa: F403, E402
from ._metadata import *  # noqa: F403, E402
from ._owned_media import *  # noqa: F403, E402
from ._shared import *  # noqa: F403, E402
from ._social import *  # noqa: F403, E402
