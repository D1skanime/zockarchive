"""Bounded, source-path-free scan facts for the private review outbox."""

import json
from copy import deepcopy


def _fit(facts: dict, *, limit: int) -> dict:
    bounded = deepcopy(facts)
    while len(json.dumps(bounded)) > limit and bounded["candidates"]:
        bounded["candidates"].pop()
        bounded["candidate_details_truncated"] = True
    if len(json.dumps(bounded)) > limit:
        return {
            "level": facts["level"],
            "diagnostic_unavailable": "facts_too_large",
            "candidate_details_truncated": True,
        }
    return bounded


def review_facts(decision) -> tuple[dict, dict]:
    """Keep up to the resolver's bounded candidates and a smaller recovery copy."""
    facts = {
        "level": decision.level.value,
        "model_version": decision.model_version,
        "catalog_versions": [
            {
                "generation_id": generation,
                "projection_version": version,
                "validity_boundary": boundary,
            }
            for generation, version, boundary in decision.catalog_versions[:32]
        ],
        "catalog_versions_truncated": len(decision.catalog_versions) > 32,
        "index_version": decision.index_version,
        "origin": decision.origin,
        "reasons": [reason[:80] for reason in decision.reasons[:8]],
        "candidate_count": decision.bounded_candidate_count,
        "ranked_candidate_count": len(decision.ranked_candidates),
        "candidate_details_truncated": False,
        "target": (
            {
                "provider": decision.target.provider,
                "provider_id": decision.target.provider_id,
            }
            if decision.target is not None
            else None
        ),
        "rank_separation": decision.rank_separation,
        "candidates": [
            {
                "provider": candidate.target.provider,
                "provider_id": candidate.target.provider_id,
                "title": candidate.selected_title,
                "rank": candidate.rank,
                "independent_evidence_count": candidate.independent_evidence_count,
                "evidence_event_ids": list(candidate.evidence_event_ids),
                "reasons": [reason[:64] for reason in candidate.reasons[:4]],
            }
            for candidate in decision.ranked_candidates
        ],
    }
    full = _fit(facts, limit=65536)
    return full, _fit(full, limit=3500)
