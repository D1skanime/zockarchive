---
status: in_progress
type: quick
task: "Add direct regression tests for accepted Phase 89 smoke contracts"
---

# Accepted Phase 89 contract tests

## Scope

Add focused host-only tests after Live-UAT approval. Cover the observed exact,
candidate, retracted, and miss resolver contracts plus the non-provisioning
100k capacity preflight. Do not start services, access a provider, or run an
unrelated test suite.

## Acceptance

- Candidate evidence cannot be reported as valid when an exact link is present.
- Retraction, exact, candidate, and miss expectations are checked from observed
  resolver and repository values.
- The 100k preflight remains explicitly non-provisioning and fails open when
  the measured smoke capacity is insufficient.
- Only the new focused test file is executed before commit.
