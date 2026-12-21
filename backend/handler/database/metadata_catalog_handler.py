"""Database boundary for catalog generations and explicit local activation."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.base_handler import DBBaseHandler
from models.metadata_catalog import CatalogGeneration, CatalogGenerationState


class DBMetadataCatalogHandler(DBBaseHandler):
    """Expose only generation state, never package paths or raw catalog bytes."""

    @begin_session
    def list_generations(self, *, session: Session = None) -> list[CatalogGeneration]:  # type: ignore
        return list(
            session.scalars(
                select(CatalogGeneration)
                .order_by(CatalogGeneration.id.desc())
                .limit(100)
            )
        )

    @begin_session
    def activate(self, generation_id: int, *, session: Session = None) -> CatalogGeneration:  # type: ignore
        generation = session.scalar(
            select(CatalogGeneration)
            .where(CatalogGeneration.id == generation_id)
            .with_for_update()
        )
        if generation is None:
            raise LookupError("catalog generation not found")
        if generation.state not in {
            CatalogGenerationState.VERIFIED,
            CatalogGenerationState.ACTIVE,
        }:
            raise ValueError("catalog generation is not verified")
        session.execute(
            update(CatalogGeneration)
            .where(CatalogGeneration.state == CatalogGenerationState.ACTIVE)
            .values(state=CatalogGenerationState.RETIRED)
        )
        generation.state = CatalogGenerationState.ACTIVE
        session.flush()
        return generation

    @begin_session
    def rollback(self, generation_id: int, *, session: Session = None) -> CatalogGeneration:  # type: ignore
        """Rollback is explicit and may select only a previously verified release."""
        return self.activate(generation_id, session=session)
