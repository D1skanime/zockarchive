"""Generate deterministic Dev catalog packages without provider traffic.

The titles and public Steam application identifiers are used solely to exercise
the conservative local catalog link. The descriptions below are original test
copy, not provider content. This tool is explicit opt-in and is never called by
application startup or a normal installation.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from handler.metadata_catalog.exporter import export_catalog  # noqa: E402
from handler.metadata_catalog.package import CatalogEntryInput  # noqa: E402

GAME_ID = "11111111-1111-4111-8111-111111111111"
DLC_ID = "22222222-2222-4222-8222-222222222222"


def _text(de: str, en: str) -> dict[str, list[dict[str, Any]]]:
    return {
        "description": [
            {"locale": "de-DE", "value": de, "provenance": {"kind": "own"}},
            {"locale": "en", "value": en, "provenance": {"kind": "own"}},
        ]
    }


def _snapshot_entries() -> list[CatalogEntryInput]:
    return [
        CatalogEntryInput(
            catalog_id=GAME_ID,
            revision=1,
            kind="game",
            title="Cyberpunk 2077",
            platform_key="win",
            identifiers=[
                {"namespace": "steam", "value": "1091500", "platform_key": "win"}
            ],
            texts=_text(
                "Originaler ZA-Entwurfstext für die lokale Katalogprüfung.",
                "Original ZA fixture text for local catalog verification.",
            ),
        ),
        CatalogEntryInput(
            catalog_id=DLC_ID,
            revision=1,
            kind="expansion",
            title="Cyberpunk 2077: Phantom Liberty",
            platform_key="win",
            identifiers=[
                {"namespace": "steam", "value": "2138330", "platform_key": "win"}
            ],
            relationships=[{"catalog_id": GAME_ID, "relation": "expansion_for"}],
            texts=_text(
                "Originaler ZA-DLC-Entwurfstext für die lokale Prüfung.",
                "Original ZA DLC fixture text for local verification.",
            ),
        ),
    ]


def _entries_for_variant(variant: str) -> tuple[list[CatalogEntryInput], str, int]:
    if variant == "snapshot":
        return _snapshot_entries(), "snapshot", 1
    if variant == "update":
        return (
            [
                CatalogEntryInput(
                    catalog_id=GAME_ID,
                    revision=2,
                    kind="game",
                    title="Cyberpunk 2077",
                    platform_key="win",
                    identifiers=[
                        {
                            "namespace": "steam",
                            "value": "1091500",
                            "platform_key": "win",
                        }
                    ],
                    texts=_text(
                        "Aktualisierter eigener ZA-Text für die lokale Katalogprüfung.",
                        "Updated original ZA text for local catalog verification.",
                    ),
                )
            ],
            "delta",
            2,
        )
    if variant == "tombstone":
        return (
            [
                CatalogEntryInput(
                    catalog_id=DLC_ID,
                    revision=2,
                    kind="expansion",
                    title="Cyberpunk 2077: Phantom Liberty",
                    platform_key="win",
                    tombstone=True,
                )
            ],
            "delta",
            3,
        )
    if variant == "ambiguous":
        entries = _snapshot_entries()
        entries.append(
            CatalogEntryInput(
                catalog_id="33333333-3333-4333-8333-333333333333",
                revision=1,
                kind="game",
                title="Cyberpunk 2077",
                platform_key="win",
                identifiers=[
                    {"namespace": "steam", "value": "1091500", "platform_key": "win"}
                ],
                fields={"edition": "Ultimate Edition"},
                texts=_text(
                    "Zweiter eigener Fixture-Eintrag für den Mehrdeutigkeitsfall.",
                    "Second original fixture entry for the ambiguous-match case.",
                ),
            )
        )
        return entries, "snapshot", 4
    raise ValueError(f"unknown fixture variant: {variant}")


def _fixture_package(variant: str):
    entries, mode, sequence = _entries_for_variant(variant)
    predecessor = {"update": "snapshot", "tombstone": "update"}.get(variant)
    base_digest = (
        hashlib.sha256(_fixture_package(predecessor).manifest).hexdigest()
        if predecessor
        else None
    )
    return export_catalog(
        namespace="za.fixture",
        release_id=f"uat-cyberpunk-{variant}-1",
        release_sequence=sequence,
        entries=entries,
        mode=mode,
        base_manifest_digest=base_digest,
    )


def _write_package(destination: Path, variant: str) -> None:
    package = _fixture_package(variant)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "manifest.json").write_bytes(package.manifest)
    for name, content in package.shards.items():
        (destination / name).write_bytes(content)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument(
        "--variant",
        choices=("all", "snapshot", "update", "tombstone", "ambiguous"),
        default="all",
    )
    args = parser.parse_args()
    variants = ("snapshot", "update", "tombstone", "ambiguous")
    if args.variant == "all":
        for variant in variants:
            _write_package(args.destination / variant, variant)
    else:
        _write_package(args.destination, args.variant)


if __name__ == "__main__":
    main()
