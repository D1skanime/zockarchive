---
phase: 55
plan: 02
status: complete
wave: 2
---

# Generation-aware cleanup summary

`CatalogLifecycleHandler` now derives cleanup intent keys from the locked
retained identity ID, its current removal generation (`version`), intent kind,
and screenshot ID when relevant. A remove-reconnect-remove sequence therefore
has a new deterministic key for its later removal generation, while a repeated
operation in the same generation remains deduplicated by the unchanged unique
constraint.

No schema migration or existing-row rewrite is required. Claim leases,
expected-version completion/failure, retained reconnect behavior, exact scan
exclusions, resource ownership, and the endpoint's partial failure response
remain unchanged. No automated tests were added or run before live UAT, per
the job rule.
