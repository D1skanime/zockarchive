"""Stable digest of a ROM's complete logical source identity."""

import hashlib
import json


def rom_source_key(fs_path: str, fs_name: str) -> str:
    """Frame both UTF-8 components so identical names in different paths differ."""
    if not isinstance(fs_path, str) or not isinstance(fs_name, str):
        raise ValueError("invalid_rom_source_identity")
    encoded = json.dumps([fs_path, fs_name], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
