"""Reuse local folder choices only after fresh, mapping-bound evidence."""

import json

from handler.scan_folder_collection_policy import collection_conflicts
from handler.scan_folder_decisions import get_folder_decision
from handler.scan_folder_directory_choices import get_directory_choice_hint
from handler.scan_folder_inventory_fingerprint import leaf_digest
from handler.scan_inventory_contracts import InventoryEvidence


def prepare_choice_revalidation(work):
    """Retain the local classification while validating its listing again."""
    state = json.loads(work.signature)
    if state["directories"]:
        state["listing_digest"] = leaf_digest(work.observed_digest)
    elif not work.subtree_digest:
        return False
    work.decision_context = json.dumps(state, separators=(",", ":"))
    work.state = "revalidate"
    work.status = "pending"
    work.cursor = 0
    work.signature = None
    return True


def apply_existing_choice(session, run, work):
    if work.status != "validated" or not work.decision_context:
        raise ValueError("inventory_choice_evidence_incomplete")
    state = json.loads(work.decision_context)
    if state.get("reason") == "independent_or_overlapping_descriptor_groups":
        work.state = work.classification = "uncertain"
        work.status = "pending_review"
        return None
    evidence = InventoryEvidence(
        digest=state.get("listing_digest") or work.subtree_digest,
        entry_count=state["count"],
        complete=True,
        classifier_version=run.classifier_version,
    )
    hint = None
    if state["directories"]:
        hint = get_directory_choice_hint(
            run.mapping_id,
            run.mapping_revision,
            work.relative_path,
            evidence,
            session=session,
        )
        choice = hint.choice if hint else None
    else:
        choice = get_folder_decision(
            run.mapping_id,
            run.mapping_revision,
            work.relative_path,
            evidence,
            session=session,
        )
    if hint:
        state["directory_choice"] = {
            "listing_digest": evidence.digest,
            "pending_tree": hint.pending_tree,
            "expected_digest": hint.tree_digest,
            "expected_entries": hint.tree_entries,
        }
        work.choice_pending = True
    if choice == "single_game" and (run.scope or work.relative_path):
        if hint:
            state["force_local_game"] = True
            work.state = "expand"
            work.status = "pending"
            work.signature = json.dumps(state, separators=(",", ":"))
        else:
            work.state = work.classification = "single_game"
            work.status = "classified"
        work.reason = "local_confirmed_single_game"
    elif (
        choice == "collection"
        and (state["primary"] > 0 or state["directories"] > 0)
        and not collection_conflicts(state)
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


def prepare_specialized_choice(session, run, work):
    """Recheck a previously reviewed directory before repeating specialized work."""
    state = json.loads(work.signature)
    if not state["directories"]:
        return False
    evidence = InventoryEvidence(
        digest=leaf_digest(work.observed_digest),
        entry_count=state["count"],
        complete=True,
        classifier_version=run.classifier_version,
    )
    hint = get_directory_choice_hint(
        run.mapping_id,
        run.mapping_revision,
        work.relative_path,
        evidence,
        session=session,
    )
    return bool(
        hint
        and hint.choice in {"single_game", "collection"}
        and (hint.choice != "collection" or not collection_conflicts(state))
        and prepare_choice_revalidation(work)
    )
