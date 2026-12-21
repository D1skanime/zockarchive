"""RQ task for an installation-local, staged metadata catalog package."""

from __future__ import annotations

from config import METADATA_CATALOG_TRUSTED_PUBLIC_KEY
from handler.database import db_metadata_catalog_handler
from handler.metadata_catalog.import_jobs import read_import_job, remove_import_job
from models.metadata_catalog import CatalogTrustLevel
from tasks.tasks import Task, TaskType, update_job_meta


class ImportMetadataCatalogTask(Task):
    def __init__(self) -> None:
        super().__init__(
            title="Import metadata catalog",
            description="Validates and stages one owned metadata catalog package",
            task_type=TaskType.GENERIC,
            enabled=True,
            manual_run=True,
        )

    async def run(self, import_id: str) -> int:
        update_job_meta({"state": "running"})
        try:
            payload = read_import_job(import_id)
            raw_shards = payload["shards"]
            if not isinstance(raw_shards, dict) or not all(
                isinstance(name, str) and isinstance(content, str)
                for name, content in raw_shards.items()
            ):
                raise ValueError("catalog import shards must be a string map")
            generation = db_metadata_catalog_handler.stage_package(
                manifest=str(payload["manifest"]).encode("utf-8"),
                shards={
                    name: content.encode("utf-8")
                    for name, content in raw_shards.items()
                },
                source_label=str(payload["source_label"]),
                trust_level=CatalogTrustLevel(str(payload["trust_level"])),
                signature=payload.get("signature") or None,
                trusted_public_key=METADATA_CATALOG_TRUSTED_PUBLIC_KEY,
            )
            update_job_meta({"state": "staged", "generation_id": generation.id})
            return generation.id
        except Exception as error:
            update_job_meta({"state": "failed", "error": str(error)[:1000]})
            raise
        finally:
            remove_import_job(import_id)


import_metadata_catalog_task = ImportMetadataCatalogTask()
