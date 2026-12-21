"""Generate fictional, redistributable catalog JSON/JSONL UAT fixtures."""

from __future__ import annotations

import argparse
from pathlib import Path

from handler.metadata_catalog.exporter import export_catalog
from handler.metadata_catalog.package import CatalogEntryInput


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    entries = [
        CatalogEntryInput(
            catalog_id="11111111-1111-4111-8111-111111111111",
            revision=1,
            kind="game",
            title="ZA Fixture One",
            platform_key="fixture-platform",
            identifiers=[{"namespace": "fixture", "value": "ONE-001"}],
            texts={
                "description": [
                    {"locale": "de-DE", "value": "Erfundener Text."},
                    {"locale": "en", "value": "Fictional text."},
                ]
            },
        ),
        CatalogEntryInput(
            catalog_id="22222222-2222-4222-8222-222222222222",
            revision=1,
            kind="expansion",
            title="ZA Fixture Expansion",
            platform_key="fixture-platform",
            identifiers=[{"namespace": "fixture", "value": "DLC-002"}],
            texts={"description": [{"locale": "en", "value": "Fictional text."}]},
        ),
    ]
    package = export_catalog(
        namespace="za.fixture",
        release_id="uat-fixture-1",
        release_sequence=1,
        entries=entries,
    )
    (args.destination / "manifest.json").write_bytes(package.manifest)
    for name, content in package.shards.items():
        (args.destination / name).write_bytes(content)


if __name__ == "__main__":
    main()
