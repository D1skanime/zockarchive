from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from handler.metadata_catalog import importer
from handler.metadata_catalog.package import CatalogPackageError
from models.metadata_catalog import CatalogTrustLevel


def _manifest() -> SimpleNamespace:
    return SimpleNamespace(
        dataset_namespace="za.publisher",
        release_id="publisher-release",
        schema_version="2",
        release_sequence=7,
        mode="snapshot",
        base_manifest_digest=None,
        source_manifest_digest=None,
    )


def test_official_import_verifies_exact_manifest_before_package_validation(
    monkeypatch,
) -> None:
    manifest_raw = b'{"dataset_namespace":"za.publisher"}'
    events: list[tuple[str, object]] = []
    generation = SimpleNamespace(id=27)

    def verify_signature(**kwargs) -> None:
        events.append(("verify", kwargs))

    def validate_package(manifest: bytes, shards: dict[str, bytes]):
        events.append(("validate", (manifest, shards)))
        return _manifest(), []

    monkeypatch.setattr(importer, "verify_ed25519_signature", verify_signature)
    monkeypatch.setattr(importer, "validate_package_files", validate_package)
    stage_generation = Mock(return_value=generation)
    monkeypatch.setattr(importer, "stage_generation", stage_generation)

    session = Mock()
    session.scalar.return_value = None
    result = importer.stage_package(
        session,
        manifest_raw=manifest_raw,
        shard_files={"entries-00001.jsonl": b"{}\n"},
        source_label="Publisher package",
        trust_level=CatalogTrustLevel.OFFICIAL,
        signature_b64="detached-signature",
        trusted_public_key_b64="configured-public-key",
    )

    session.scalar.assert_called_once()
    assert result is generation
    assert events == [
        (
            "verify",
            {
                "manifest_bytes": manifest_raw,
                "signature_b64": "detached-signature",
                "trusted_public_key_b64": "configured-public-key",
            },
        ),
        ("validate", (manifest_raw, {"entries-00001.jsonl": b"{}\n"})),
    ]
    assert (
        stage_generation.call_args.kwargs["trust_level"] is CatalogTrustLevel.OFFICIAL
    )
    assert stage_generation.call_args.kwargs["namespace"] == "za.publisher"


def test_official_import_rejects_missing_or_invalid_signature_before_staging(
    monkeypatch,
) -> None:
    validate_package_files = Mock()
    stage_generation = Mock()
    monkeypatch.setattr(importer, "validate_package_files", validate_package_files)
    monkeypatch.setattr(importer, "stage_generation", stage_generation)

    with pytest.raises(CatalogPackageError, match="signature is invalid"):
        monkeypatch.setattr(
            importer,
            "verify_ed25519_signature",
            Mock(side_effect=CatalogPackageError("signature is invalid")),
        )
        importer.stage_package(
            Mock(),
            manifest_raw=b"changed manifest",
            shard_files={"entries-00001.jsonl": b"changed shard"},
            source_label="Publisher package",
            trust_level=CatalogTrustLevel.OFFICIAL,
            signature_b64="old-signature",
            trusted_public_key_b64="other-public-key",
        )

    with pytest.raises(importer.CatalogImportConflict, match="has no signature"):
        importer.stage_package(
            Mock(),
            manifest_raw=b"manifest",
            shard_files={"entries-00001.jsonl": b"shard"},
            source_label="Publisher package",
            trust_level=CatalogTrustLevel.OFFICIAL,
        )

    validate_package_files.assert_not_called()
    stage_generation.assert_not_called()


def test_local_import_cannot_stage_over_existing_official_namespace(
    monkeypatch,
) -> None:
    session = Mock()
    session.scalar.return_value = 5
    monkeypatch.setattr(
        importer, "validate_package_files", Mock(return_value=(_manifest(), []))
    )
    stage_generation = Mock()
    monkeypatch.setattr(importer, "stage_generation", stage_generation)

    with pytest.raises(
        importer.CatalogImportConflict,
        match="local package cannot replace an official catalog namespace",
    ):
        importer.stage_package(
            session,
            manifest_raw=b"local manifest",
            shard_files={"entries-00001.jsonl": b"{}\n"},
            source_label="Local package",
            trust_level=CatalogTrustLevel.LOCAL,
        )

    stage_generation.assert_not_called()
