import base64

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from handler.metadata_catalog.exporter import export_catalog
from handler.metadata_catalog.package import (
    CatalogEntryInput,
    CatalogPackageError,
    validate_package_files,
)
from handler.metadata_catalog.trust import verify_ed25519_signature


def _entry() -> CatalogEntryInput:
    return CatalogEntryInput(
        catalog_id="11111111-1111-4111-8111-111111111111",
        revision=4,
        kind="game",
        title="Cyberpunk 2077",
        platform_key="win",
        identifiers=[
            {
                "namespace": "steam",
                "value": "1091500",
                "platform_key": "win",
                "context": "base",
            }
        ],
        texts={
            "description": [
                {
                    "locale": "de-DE",
                    "value": "Eigener deutscher ZA-Testtext.",
                    "provenance": {"source": "operator"},
                },
                {
                    "locale": "en-US",
                    "value": "Original ZA test text.",
                    "provenance": {"source": "operator"},
                },
            ]
        },
    )


def test_exported_local_package_reimports_with_exact_manifest_shards() -> None:
    package = export_catalog(
        namespace="za.local",
        release_id="uat-export",
        release_sequence=4,
        entries=[_entry()],
    )

    manifest, entries = validate_package_files(package.manifest, package.shards)

    assert manifest.dataset_namespace == "za.local"
    assert manifest.mode == "snapshot"
    assert manifest.shards[0].name == "entries-00001.jsonl"
    assert entries == [_entry()]


def test_package_validation_rejects_missing_or_changed_export_shard() -> None:
    package = export_catalog(
        namespace="za.local",
        release_id="uat-export",
        release_sequence=4,
        entries=[_entry()],
    )

    with pytest.raises(CatalogPackageError, match="exactly match"):
        validate_package_files(package.manifest, {})
    shard = package.shards["entries-00001.jsonl"]
    changed_shard = bytes([shard[0] ^ 1]) + shard[1:]
    with pytest.raises(CatalogPackageError, match="digest"):
        validate_package_files(
            package.manifest,
            {"entries-00001.jsonl": changed_shard},
        )


def test_official_signature_requires_the_configured_public_key() -> None:
    private_key = Ed25519PrivateKey.generate()
    manifest = b'{"dataset_namespace":"za.fixture"}'
    signature = base64.b64encode(private_key.sign(manifest)).decode("ascii")
    public_key = base64.b64encode(
        private_key.public_key().public_bytes(
            serialization.Encoding.Raw,
            serialization.PublicFormat.Raw,
        )
    ).decode("ascii")

    verify_ed25519_signature(
        manifest_bytes=manifest,
        signature_b64=signature,
        trusted_public_key_b64=public_key,
    )
    with pytest.raises(CatalogPackageError, match="signature is invalid"):
        verify_ed25519_signature(
            manifest_bytes=manifest + b" changed",
            signature_b64=signature,
            trusted_public_key_b64=public_key,
        )
    with pytest.raises(CatalogPackageError, match="not configured"):
        verify_ed25519_signature(
            manifest_bytes=manifest,
            signature_b64=signature,
            trusted_public_key_b64=None,
        )
