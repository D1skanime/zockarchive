---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Legacy community-evidence withdrawal compatibility

## Scope

Preserve existing schema-2 withdrawals after canonical provider namespaces
make new `screenscraper` evidence use the `ss` semantic key.

## Steps

1. Keep the new canonical evidence key for staging and add a deterministic
   legacy-key calculation only for withdrawal matching.
2. Fail closed for malformed stored legacy evidence and document that the
   external provenance spelling remains unchanged.
3. Run focused Python compilation, scoped Trunk, and whitespace diff checks.
