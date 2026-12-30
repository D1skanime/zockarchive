"""Resumable historical provider projection for catalog contribution filters."""

from sqlalchemy import delete, select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.contribution_provider_keys import contribution_providers
from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField
from models.metadata_catalog_provider_projection import (
    CatalogContributionProvider,
    CatalogContributionProviderBuild,
)

BATCH_SIZE = 20


def process_contribution_provider_batch(namespace: str) -> bool:
    """Lock bounded fields so concurrent edits cannot publish stale labels."""
    with sync_session.begin() as session:
        build = session.get(
            CatalogContributionProviderBuild, namespace, with_for_update=True
        )
        if build is None or build.state == "ready":
            return False
        build.state = "running"
        ids = list(
            session.scalars(
                select(CatalogCurationField.id)
                .join(
                    CatalogCurationDraft,
                    CatalogCurationDraft.id == CatalogCurationField.draft_id,
                )
                .where(
                    CatalogCurationDraft.namespace == namespace,
                    CatalogCurationField.id > build.cursor,
                )
                .order_by(CatalogCurationField.id)
                .limit(BATCH_SIZE)
            )
        )
        if not ids:
            build.state = "ready"
            return False
        fields = list(
            session.scalars(
                select(CatalogCurationField)
                .where(CatalogCurationField.id.in_(ids))
                .order_by(CatalogCurationField.id)
                .with_for_update()
            )
        )
        session.execute(
            delete(CatalogContributionProvider).where(
                CatalogContributionProvider.field_id.in_([field.id for field in fields])
            )
        )
        session.add_all(
            CatalogContributionProvider(field_id=field.id, provider=provider)
            for field in fields
            for provider in sorted(
                contribution_providers(field.field, field.value, field.provenance)
            )
        )
        build.cursor = ids[-1]
        build.processed += len(fields)
        return True


def build_contribution_providers(namespace: str) -> None:
    """Resume short transactions until the namespace projection is complete."""
    try:
        while process_contribution_provider_batch(namespace):
            pass
    except Exception:
        with sync_session.begin() as session:
            build = session.get(
                CatalogContributionProviderBuild, namespace, with_for_update=True
            )
            if build is not None and build.state != "ready":
                build.state = "failed"
        raise
