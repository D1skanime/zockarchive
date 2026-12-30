"""Community evidence withdrawal operations for local curation."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.metadata_catalog.exporter import CatalogExport, export_catalog
from handler.metadata_catalog.importer import entry_input_from_database
from handler.metadata_catalog.package import stable_evidence_key
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogEntry,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)


class MetadataCatalogEvidenceWithdrawal:
    """Read generation evidence and export an explicitly requested withdrawal."""

    @begin_session
    def list_generation_community_evidence(
        self, generation_id: int, *, session: Session = None
    ) -> list[dict[str, object]]:  # type: ignore
        """Expose bounded active-generation evidence for deliberate withdrawal."""
        generation = session.get(CatalogGeneration, generation_id)
        if generation is None:
            raise LookupError("catalog generation not found")
        rows = session.execute(
            select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
            .join(
                CatalogCommunityIdentityLink,
                CatalogCommunityEvidence.identity_link_id
                == CatalogCommunityIdentityLink.id,
            )
            .where(CatalogCommunityEvidence.generation_id == generation_id)
            .order_by(CatalogCommunityEvidence.evidence_key)
        )
        return [
            {
                "evidence_key": evidence.evidence_key,
                "catalog_id": identity.catalog_id,
                "provider_namespace": evidence.provider_namespace,
                "provider_id": evidence.provider_id,
                "original_title": str(evidence.original_context.get("title", "")),
                "state": evidence.state.value,
                "withdrawn": evidence.state is CatalogCommunityEvidenceState.TOMBSTONED,
            }
            for evidence, identity in rows
        ]

    @begin_session
    def export_community_withdrawal(
        self, generation_id: int, evidence_key: str, *, session: Session = None
    ) -> CatalogExport:  # type: ignore
        """Create a local delta package that withdraws one reviewed evidence key."""
        generation = session.get(CatalogGeneration, generation_id)
        if generation is None:
            raise LookupError("catalog generation not found")
        if generation.state is not CatalogGenerationState.ACTIVE:
            raise ValueError("only active generation evidence can be withdrawn")
        release = session.get(CatalogRelease, generation.release_id)
        assert release is not None
        row = session.execute(
            select(CatalogCommunityEvidence, CatalogCommunityIdentityLink, CatalogEntry)
            .join(
                CatalogCommunityIdentityLink,
                CatalogCommunityEvidence.identity_link_id
                == CatalogCommunityIdentityLink.id,
            )
            .join(
                CatalogEntry,
                (CatalogEntry.generation_id == CatalogCommunityEvidence.generation_id)
                & (CatalogEntry.catalog_id == CatalogCommunityIdentityLink.catalog_id),
            )
            .where(
                CatalogCommunityEvidence.generation_id == generation_id,
                CatalogCommunityEvidence.evidence_key == evidence_key,
                CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.ACTIVE,
            )
        ).one_or_none()
        if row is None:
            raise LookupError("active community evidence not found")
        evidence, _identity, entry = row
        entry_input = entry_input_from_database(session, entry)
        withdrawal_items = []
        found = False
        for item in entry_input.learning_evidence:
            if stable_evidence_key(release.namespace, item) == evidence.evidence_key:
                withdrawal_items.append(
                    item.model_copy(
                        update={
                            "state": "tombstoned",
                            "retracted_evidence_key": evidence.evidence_key,
                        }
                    )
                )
                found = True
            else:
                withdrawal_items.append(item)
        if not found:
            raise ValueError("community evidence no longer matches its release")
        withdrawal_entry = entry_input.model_copy(
            update={"learning_evidence": withdrawal_items}
        )
        return export_catalog(
            namespace=release.namespace,
            release_id=f"local-withdrawal-{uuid.uuid4()}",
            release_sequence=release.release_sequence + 1,
            entries=[withdrawal_entry],
            schema_version="2",
            mode="delta",
            base_manifest_digest=generation.manifest_digest,
        )
