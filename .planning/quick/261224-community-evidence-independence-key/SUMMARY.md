---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Community evidence independence key summary

Catalog evidence now carries a correlation digest that excludes its package
namespace but retains the identity, normalized provider target, original
context, upstream provenance, and revision. Learning deduplicates community
evidence by that digest, so a copied package cannot create a second independent
example. Package evidence keys remain namespace-qualified for release lifecycle
and withdrawal boundaries. Malformed legacy provenance fails closed by omitting
only that community suggestion.

Verification passed: focused `uv run python -m compileall`, scoped `trunk fmt`,
scoped `trunk check --no-fix`, and `git diff --check`. No tests, runtime,
browser, provider, database, Docker, NAS, Portainer, or deployment action ran.
