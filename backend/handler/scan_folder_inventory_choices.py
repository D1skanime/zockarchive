"""Reuse local folder choices only after fresh, mapping-bound evidence."""

import json

from handler.scan_folder_decisions import get_folder_decision
from handler.scan_inventory_contracts import InventoryEvidence


def prepare_choice_revalidation(work):
    """Retain the local classification while validating its listing again."""
    state = json.loads(work.signature)
    if state["directories"] or not work.subtree_digest:
        return False
    work.decision_context = work.signature
    work.state = "revalidate"
    work.status = "pending"
    work.cursor = 0
    work.signature = None
    return True


def apply_existing_choice(session, run, work):
    if (
        work.status != "validated"
        or not work.decision_context
        or not work.subtree_digest
    ):
        raise ValueError("inventory_choice_evidence_incomplete")
    state = json.loads(work.decision_context)
    evidence = InventoryEvidence(
        digest=work.subtree_digest,
        entry_count=state["count"],
        complete=True,
        classifier_version=run.classifier_version,
    )
    choice = get_folder_decision(
        run.mapping_id,
        run.mapping_revision,
        work.relative_path,
        evidence,
        session=session,
    )
    if choice == "single_game" and (run.scope or work.relative_path):
        work.state = work.classification = "single_game"
        work.status = "classified"
        work.reason = "local_confirmed_single_game"
    elif (
        choice == "collection"
        and state["primary"] > 0
        and not any(state[key] for key in ("descriptors", "disc", "non_independent"))
    ):
        state["force_collection"] = True
        state["local_choice_collection"] = True
        work.state = "expand"
        work.status = "pending"
        work.classification = "collection"
        work.reason = "local_confirmed_collection"
        work.signature = json.dumps(state, separators=(",", ":"))
    else:
        work.state = work.classification = "uncertain"
        work.status = "pending_review"
    return choice
