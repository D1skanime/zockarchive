"""Select generations that can contain effective withdrawal records."""

from models.metadata_catalog import CatalogGeneration, CatalogGenerationState


def effective_withdrawal_generation():
    """A previously active withdrawal remains effective across later switches."""
    return CatalogGeneration.state.in_(
        (CatalogGenerationState.ACTIVE, CatalogGenerationState.RETIRED)
    )
