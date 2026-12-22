"""Generate redistributable Dev catalog fixtures without provider traffic.

The titles and public Steam application identifiers are used solely to exercise
the conservative local catalog link. The descriptions below are original test
copy, not provider content. This tool is explicit opt-in and is never called by
application startup or a normal installation.
"""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from handler.metadata_catalog.exporter import export_catalog  # noqa: E402
from handler.metadata_catalog.package import CatalogEntryInput  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--entries", type=int, default=2)
    parser.add_argument("--release", default="uat-cyberpunk-snapshot-1")
    args = parser.parse_args()
    if not 1 <= args.entries <= 100_000:
        parser.error("--entries must be between 1 and 100000")
    args.destination.mkdir(parents=True, exist_ok=True)
    entries = [
        CatalogEntryInput(
            catalog_id="11111111-1111-4111-8111-111111111111",
            revision=1,
            kind="game",
            title="Cyberpunk 2077",
            platform_key="win",
            identifiers=[
                {"namespace": "steam", "value": "1091500", "platform_key": "win"}
            ],
            texts={
                "description": [
                    {
                        "locale": "de-DE",
                        "value": "Originaler ZA-Entwurfstext für die lokale Katalogprüfung.",
                    },
                    {
                        "locale": "en",
                        "value": "Original ZA fixture text for local catalog verification.",
                    },
                ]
            },
        ),
        CatalogEntryInput(
            catalog_id="22222222-2222-4222-8222-222222222222",
            revision=1,
            kind="expansion",
            title="Cyberpunk 2077: Phantom Liberty",
            platform_key="win",
            identifiers=[
                {"namespace": "steam", "value": "2138330", "platform_key": "win"}
            ],
            texts={
                "description": [
                    {
                        "locale": "de-DE",
                        "value": "Originaler ZA-DLC-Entwurfstext für die lokale Prüfung.",
                    },
                    {
                        "locale": "en",
                        "value": "Original ZA DLC fixture text for local verification.",
                    },
                ]
            },
        ),
    ]
    for number in range(3, args.entries + 1):
        entries.append(
            CatalogEntryInput(
                catalog_id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"za-fixture-{number}")),
                revision=1,
                kind="game",
                title=f"Synthetic catalog fixture {number}",
                platform_key="win",
                identifiers=[{"namespace": "fixture", "value": f"GAME-{number:06d}"}],
            )
        )
    package = export_catalog(
        namespace="za.fixture",
        release_id=args.release,
        release_sequence=1,
        entries=entries,
    )
    (args.destination / "manifest.json").write_bytes(package.manifest)
    for name, content in package.shards.items():
        (args.destination / name).write_bytes(content)


if __name__ == "__main__":
    main()
