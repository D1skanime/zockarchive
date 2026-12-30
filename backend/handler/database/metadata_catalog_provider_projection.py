"""State of the namespace-scoped contribution provider projection."""

from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.metadata_catalog_provider_projection import CatalogContributionProviderBuild


class MetadataCatalogProviderProjection:
    """Keep incomplete historical provider data out of filtered results."""

    @begin_session
    def get_contribution_provider_state(self, namespace: str, *, session: Session = None) -> dict:  # type: ignore
        build = session.get(CatalogContributionProviderBuild, namespace)
        return {
            "state": build.state if build else "unavailable",
            "processed": build.processed if build else 0,
            "updated_at": build.updated_at if build else None,
        }

    @begin_session
    def prepare_contribution_provider_index(self, namespace: str, *, session: Session = None) -> str:  # type: ignore
        build = session.get(
            CatalogContributionProviderBuild, namespace, with_for_update=True
        )
        if build is None:
            build = CatalogContributionProviderBuild(
                namespace=namespace, state="queued", cursor=0, processed=0
            )
            session.add(build)
        elif build.state == "failed":
            build.state = "queued"
        session.flush()
        return build.state

    @begin_session
    def fail_contribution_provider_enqueue(self, namespace: str, *, session: Session = None) -> None:  # type: ignore
        build = session.get(
            CatalogContributionProviderBuild, namespace, with_for_update=True
        )
        if build and build.state == "queued":
            build.state = "failed"
