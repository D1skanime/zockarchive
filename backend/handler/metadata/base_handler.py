"""Compatibility facade for shared metadata lookup contracts.

Provider adapters import this path directly. The focused modules retain the
implementation while this facade keeps those public imports stable.
"""

from .metadata_platforms import UniversalPlatformSlug
from .metadata_search import (
    LEADING_ARTICLE_PATTERN,
    MAME_XML_KEY,
    METADATA_FIXTURES_DIR,
    MULTIPLE_SPACE_PATTERN,
    NON_WORD_SPACE_PATTERN,
    PS1_SERIAL_INDEX_KEY,
    PS2_OPL_KEY,
    PS2_OPL_REGEX,
    PS2_SERIAL_INDEX_KEY,
    PS3_SERIAL_INDEX_KEY,
    PSP_SERIAL_INDEX_KEY,
    SCUMMVM_INDEX_KEY,
    SENSITIVE_KEYS,
    SENSITIVE_KEYS_REGEX,
    SONY_SERIAL_REGEX,
    SWITCH_PRODUCT_ID_REGEX,
    SWITCH_TITLEDB_REGEX,
    BaseRom,
    MetadataHandler,
    _normalize_search_term,
    restore_sensitive_query_params,
    strip_sensitive_query_params,
)

__all__ = [
    "BaseRom",
    "LEADING_ARTICLE_PATTERN",
    "MAME_XML_KEY",
    "METADATA_FIXTURES_DIR",
    "MULTIPLE_SPACE_PATTERN",
    "MetadataHandler",
    "NON_WORD_SPACE_PATTERN",
    "PS1_SERIAL_INDEX_KEY",
    "PS2_OPL_KEY",
    "PS2_OPL_REGEX",
    "PS2_SERIAL_INDEX_KEY",
    "PS3_SERIAL_INDEX_KEY",
    "PSP_SERIAL_INDEX_KEY",
    "SCUMMVM_INDEX_KEY",
    "SENSITIVE_KEYS",
    "SENSITIVE_KEYS_REGEX",
    "SONY_SERIAL_REGEX",
    "SWITCH_PRODUCT_ID_REGEX",
    "SWITCH_TITLEDB_REGEX",
    "UniversalPlatformSlug",
    "_normalize_search_term",
    "restore_sensitive_query_params",
    "strip_sensitive_query_params",
]
