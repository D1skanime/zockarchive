from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from models.metadata_catalog import CatalogTrustLevel
from tasks.manual import import_metadata_catalog


@pytest.mark.asyncio
async def test_official_import_task_passes_configured_trust_to_staging(
    monkeypatch,
) -> None:
    stage_package = Mock(return_value=SimpleNamespace(id=42))
    update_job_meta = Mock()
    remove_import_job = Mock()
    monkeypatch.setattr(
        import_metadata_catalog,
        "read_import_job",
        Mock(
            return_value={
                "manifest": '{"schema_version":"2"}',
                "shards": {"entries-00001.jsonl": "{}\n"},
                "source_label": "Publisher package",
                "trust_level": "official",
                "signature": "detached-signature",
            }
        ),
    )
    monkeypatch.setattr(
        import_metadata_catalog.db_metadata_catalog_handler,
        "stage_package",
        stage_package,
    )
    monkeypatch.setattr(import_metadata_catalog, "update_job_meta", update_job_meta)
    monkeypatch.setattr(import_metadata_catalog, "remove_import_job", remove_import_job)
    monkeypatch.setattr(
        import_metadata_catalog, "METADATA_CATALOG_TRUSTED_PUBLIC_KEY", "configured-key"
    )

    result = await import_metadata_catalog.ImportMetadataCatalogTask().run("import-id")

    assert result == 42
    stage_package.assert_called_once_with(
        manifest=b'{"schema_version":"2"}',
        shards={"entries-00001.jsonl": b"{}\n"},
        source_label="Publisher package",
        trust_level=CatalogTrustLevel.OFFICIAL,
        signature="detached-signature",
        trusted_public_key="configured-key",
    )
    assert update_job_meta.call_args_list == [
        call({"state": "running"}),
        call({"state": "staged", "generation_id": 42}),
    ]
    remove_import_job.assert_called_once_with("import-id")


@pytest.mark.asyncio
async def test_import_task_rejects_non_string_shards_and_cleans_up(monkeypatch) -> None:
    stage_package = Mock()
    update_job_meta = Mock()
    remove_import_job = Mock()
    monkeypatch.setattr(
        import_metadata_catalog,
        "read_import_job",
        Mock(return_value={"shards": {"entries-00001.jsonl": 3}}),
    )
    monkeypatch.setattr(
        import_metadata_catalog.db_metadata_catalog_handler,
        "stage_package",
        stage_package,
    )
    monkeypatch.setattr(import_metadata_catalog, "update_job_meta", update_job_meta)
    monkeypatch.setattr(import_metadata_catalog, "remove_import_job", remove_import_job)

    with pytest.raises(ValueError, match="shards must be a string map"):
        await import_metadata_catalog.ImportMetadataCatalogTask().run("import-id")

    stage_package.assert_not_called()
    assert update_job_meta.call_args_list[0] == call({"state": "running"})
    assert update_job_meta.call_args_list[1].args[0]["state"] == "failed"
    remove_import_job.assert_called_once_with("import-id")
