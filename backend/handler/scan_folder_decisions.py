"""Persist local structure choices, never game identities or learning evidence.

Callers enforce their existing scan permissions and supply complete, freshly
observed evidence. A mapping row lock serializes concurrent confirmations.
"""

import re

from sqlalchemy import select

from decorators.database import begin_session
from handler.filesystem.storage_resolver import normalize_relative_path
from handler.scan_collection_policy import digest_path, mapping_binding
from handler.scan_inventory_contracts import InventoryEvidence
from handler.storage.read_context import MappingReadContext
from models.scan_folder_decision import ScanFolderDecision, ScanFolderDecisionEvent
from models.storage import PlatformStorageMapping


def _validate_evidence(evidence):
    if (
        not isinstance(evidence, InventoryEvidence)
        or evidence.complete is not True
        or evidence.schema_version != 1
        or (
            not isinstance(evidence.digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", evidence.digest) is None
            or type(evidence.classifier_version) is not int
            or evidence.classifier_version < 1
            or type(evidence.entry_count) is not int
            or evidence.entry_count < 0
        )
    ):
        raise ValueError("folder_evidence_incomplete")


def _mapping(session, mapping_id, revision, *, lock):
    validated = MappingReadContext(mapping_id, revision, session=session).validate()
    query = select(PlatformStorageMapping).where(
        PlatformStorageMapping.id == mapping_id
    )
    if lock:
        query = query.with_for_update()
    mapping = session.scalar(query.execution_options(populate_existing=True))
    if (
        mapping is None
        or not mapping.active
        or mapping.version != revision
        or (
            mapping.storage_root_id != validated.storage_root_id
            or mapping.relative_path != validated.relative_path
        )
    ):
        raise ValueError("folder_mapping_changed")
    return mapping


def _find(session, mapping, path):
    normalize_relative_path(path, allow_root=True)
    if len(path) > 700:
        raise ValueError("folder_path_too_long")
    row = session.scalar(
        select(ScanFolderDecision).where(
            ScanFolderDecision.mapping_id == mapping.id,
            ScanFolderDecision.binding_digest == mapping_binding(mapping),
            ScanFolderDecision.path_digest == digest_path(path),
        )
    )
    if row is not None and (
        row.storage_root_id != mapping.storage_root_id
        or row.mapping_relative_path != mapping.relative_path
        or row.relative_path != path
    ):
        raise ValueError("folder_binding_collision")
    return row


@begin_session
def get_folder_decision(mapping_id, revision, path, evidence, *, session=None):
    """Return a choice only for a complete, unchanged structural observation."""
    try:
        _validate_evidence(evidence)
    except ValueError:
        return None
    mapping = _mapping(session, mapping_id, revision, lock=False)
    row = _find(session, mapping, path)
    if (
        row is None
        or row.decision == "revoked"
        or row.pending_tree
        or (
            row.classifier_version != evidence.classifier_version
            or row.structure_digest != evidence.digest
            or row.entry_count != evidence.entry_count
        )
    ):
        return None
    return row.decision


@begin_session
def save_folder_decision(
    mapping_id, revision, path, evidence, decision, actor_id, *, session=None
):
    """Confirm or revoke a local choice without duplicating repeated events."""
    _validate_evidence(evidence)
    if decision not in {"collection", "single_game", "revoked"}:
        raise ValueError("invalid_folder_decision")
    if type(actor_id) is not int or actor_id < 1:
        raise ValueError("invalid_folder_actor")
    mapping = _mapping(session, mapping_id, revision, lock=True)
    row = _find(session, mapping, path)
    if row is None:
        if decision == "revoked":
            return None
        row = ScanFolderDecision(
            mapping_id=mapping.id,
            storage_root_id=mapping.storage_root_id,
            mapping_relative_path=mapping.relative_path,
            binding_digest=mapping_binding(mapping),
            relative_path=path,
            path_digest=digest_path(path),
        )
        session.add(row)
    elif (
        row.decision == decision
        and row.classifier_version == evidence.classifier_version
        and row.structure_digest == evidence.digest
        and row.entry_count == evidence.entry_count
    ):
        return row
    row.decision = decision
    row.actor_id = actor_id
    row.provenance = "operator"
    row.classifier_version = evidence.classifier_version
    row.structure_digest = evidence.digest
    row.entry_count = evidence.entry_count
    row.listing_digest = None
    row.listing_count = None
    row.pending_tree = False
    session.flush()
    session.add(
        ScanFolderDecisionEvent(
            decision_id=row.id,
            decision=decision,
            actor_id=actor_id,
            provenance="operator",
            classifier_version=evidence.classifier_version,
            structure_digest=evidence.digest,
            entry_count=evidence.entry_count,
        )
    )
    session.flush()
    return row
