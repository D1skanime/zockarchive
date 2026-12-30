"""Maintain explicit provider references alongside private field mutations."""

from sqlalchemy import delete
from sqlalchemy.orm import Session

from handler.metadata_catalog.contribution_provider_keys import contribution_providers
from models.metadata_catalog import CatalogCurationField
from models.metadata_catalog_provider_projection import CatalogContributionProvider


def replace_contribution_providers(
    session: Session, field: CatalogCurationField
) -> None:
    """Replace one locked field's derived labels in its transaction."""
    providers = contribution_providers(field.field, field.value, field.provenance)
    session.execute(
        delete(CatalogContributionProvider).where(
            CatalogContributionProvider.field_id == field.id
        )
    )
    session.add_all(
        CatalogContributionProvider(field_id=field.id, provider=value)
        for value in sorted(providers)
    )
