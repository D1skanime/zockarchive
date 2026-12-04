"""Compatibility exports for the ROM aggregate.

The package keeps the established ``models.rom`` import path while individual
ROM model families live in focused modules. Every ORM class has one
definition, so mapper registration and class identity remain stable.

The `from ._x import *` statements below are alphabetised by the formatter,
not by dependency order. That is safe because the one real (non
type-checking) cross-submodule dependency, `_aggregate` needing
`_aggregate_properties`/`_file`/`_shared` for `Rom`'s mixin, `has_soundtrack`,
`multi_file` and the incarnation-token wiring, and `_metadata` needing
`_aggregate` for `METADATA_SOURCE_COLUMNS`, is expressed as a direct
`from models.rom._x import Y` import inside that submodule, which loads `_x`
immediately regardless of where this file's own wildcard import for `_x`
happens to sit. Every other cross-class reference resolves through the
SQLAlchemy declarative registry by name, the same way `Rom` already relates
to `Save`/`Screenshot`/`State` in their own modules. `_aggregate_properties`
holds `Rom`'s derived properties/validators/`__repr__` (not a public ROM
model), so it has no wildcard import of its own here.
"""

import sys

_SUBMODULES = (
    "_shared",
    "_file",
    "_component",
    "_owned_media",
    "_social",
    "_source_identity",
    "_aggregate_properties",
    "_aggregate",
    "_metadata",
)


def __getattr__(name: str):
    """Expose already-registered classes during a partial/circular import.

    This fallback is load-bearing, not a dead safety net: `_component` is
    loaded before `_shared`'s wildcard import below runs (alphabetical
    order), and its bottom-of-file import of
    `models.pc_component_owned_media_placement` reaches back into this
    package mid-load for `RomOwnedMediaSurface` via `from models.rom import
    ...`. At that point `sys.modules['models.rom']` itself does not have
    the name yet, but `_shared` is already fully loaded in `sys.modules`
    (pulled in eagerly by `_aggregate`'s own real import, which this file
    processes first), so the lookup below finds it.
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
from ._source_identity import *  # noqa: F403, E402
