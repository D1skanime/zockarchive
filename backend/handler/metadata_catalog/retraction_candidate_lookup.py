"""Filter evidence against withdrawn semantic keys in bounded candidate pages."""

from sqlalchemy import select

from handler.metadata_catalog.community_retractions import (
    community_evidence_independence_key_for,
)
from handler.metadata_catalog.publication_base_evidence_guard import (
    indexed_withdrawn_keys,
)
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityIdentityLink,
)

PAGE_SIZE = 100


def unretracted_candidates(
    session, statement, *, index_complete: bool, additional_keys
):
    """Never load historical withdrawals; missing indexes suppress unknown candidates."""
    after_id = 0
    while True:
        ids = list(
            session.scalars(
                statement.where(CatalogCommunityEvidence.id > after_id)
                .order_by(CatalogCommunityEvidence.id)
                .limit(PAGE_SIZE)
            )
        )
        if not ids:
            break
        after_id = ids[-1]
        batch = session.execute(
            select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
            .join(
                CatalogCommunityIdentityLink,
                CatalogCommunityIdentityLink.id
                == CatalogCommunityEvidence.identity_link_id,
            )
            .where(CatalogCommunityEvidence.id.in_(ids))
            .order_by(CatalogCommunityEvidence.id)
        ).all()
        candidates = []
        for evidence, identity in batch:
            try:
                key = community_evidence_independence_key_for(evidence, identity)
            except (KeyError, TypeError, ValueError):
                continue
            candidates.append((evidence, identity, key))
        keys = {key for _, _, key in candidates}
        withdrawn = indexed_withdrawn_keys(session, keys) if index_complete else keys
        if additional_keys is not None:
            withdrawn.update(additional_keys)
        for evidence, identity, key in candidates:
            if key not in withdrawn:
                yield evidence, identity, key
