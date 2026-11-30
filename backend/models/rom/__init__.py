"""Compatibility exports for the ROM aggregate.

The package keeps the established ``models.rom`` import path while individual
ROM model families are moved into focused modules.  Every ORM class has one
definition, so mapper registration and class identity remain stable.
"""

from .models import *  # noqa: F403
