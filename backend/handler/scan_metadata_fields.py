"""Project persistable provider attributes onto a ROM scan row."""

from typing import Any


def _apply_metadata_handler_fields(
    rom_attrs: dict[str, Any], handler_data: dict[str, Any]
) -> None:
    """Apply persisted provider fields while keeping derived media out of the model."""
    for key, field_value in handler_data.items():
        if key in {
            "url_artworks",
            "url_logos",
            "url_title_screens",
            "title_screens_checked",
            "media",
            "metadata",
        }:
            continue
        if field_value:
            rom_attrs[key] = field_value
