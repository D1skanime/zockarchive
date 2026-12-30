"""Stage directory choices until their complete subtree has been checked."""

from dataclasses import dataclass

from decorators.database import begin_session
from handler.scan_folder_decisions import (
    _find,
    _mapping,
    _validate_evidence,
    save_folder_decision,
)
from handler.scan_inventory_contracts import InventoryEvidence


@dataclass(frozen=True, slots=True)
class DirectoryChoiceHint:
    choice: str
    pending_tree: bool
    tree_digest: str
    tree_entries: int


@begin_session
def get_directory_choice_hint(mapping_id, revision, path, evidence, *, session=None):
    """Return a hint only for the same complete, freshly checked listing."""
    _validate_evidence(evidence)
    mapping = _mapping(session, mapping_id, revision, lock=False)
    row = _find(session, mapping, path)
    if (
        row is None
        or row.decision == "revoked"
        or row.listing_digest != evidence.digest
        or row.listing_count != evidence.entry_count
        or row.classifier_version != evidence.classifier_version
    ):
        return None
    return DirectoryChoiceHint(
        row.decision, row.pending_tree, row.structure_digest, row.entry_count
    )


@begin_session
def save_directory_choice(
    mapping_id,
    revision,
    path,
    evidence,
    choice,
    actor_id,
    *,
    reconfirm=False,
    session=None
):
    """Record an operator choice without assuming unobserved descendants are fresh."""
    _validate_evidence(evidence)
    mapping = _mapping(session, mapping_id, revision, lock=True)
    current = _find(session, mapping, path)
    if (
        current is not None
        and not reconfirm
        and current.decision == choice
        and current.listing_digest == evidence.digest
        and current.listing_count == evidence.entry_count
        and current.classifier_version == evidence.classifier_version
    ):
        return current
    row = save_folder_decision(
        mapping_id, revision, path, evidence, choice, actor_id, session=session
    )
    if row is not None and choice != "revoked":
        row.listing_digest = evidence.digest
        row.listing_count = evidence.entry_count
        row.pending_tree = True
    return row


@begin_session
def activate_directory_choice(
    mapping_id,
    revision,
    path,
    listing_digest,
    tree_digest,
    tree_entries,
    *,
    classifier_version=1,
    session=None
):
    """Activate only a still-identical pending choice after subtree validation."""
    evidence = InventoryEvidence(
        digest=tree_digest,
        entry_count=tree_entries,
        complete=True,
        classifier_version=classifier_version,
    )
    _validate_evidence(evidence)
    mapping = _mapping(session, mapping_id, revision, lock=True)
    row = _find(session, mapping, path)
    if (
        row is None
        or row.decision == "revoked"
        or not row.pending_tree
        or row.listing_digest != listing_digest
        or row.classifier_version != evidence.classifier_version
    ):
        raise ValueError("folder_choice_changed")
    row.structure_digest = tree_digest
    row.entry_count = tree_entries
    row.pending_tree = False
