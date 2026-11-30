"""Compatibility exports for the ROM aggregate.

The package keeps the established ``models.rom`` import path while individual
ROM model families are moved into focused modules.  Every ORM class has one
definition, so mapper registration and class identity remain stable.
"""

import sys


def __getattr__(name: str):
    """Expose already-registered aggregate classes during circular imports."""
    return getattr(sys.modules[f"{__name__}.za_models"], name)


from .za_models import *  # noqa: F403, E402
