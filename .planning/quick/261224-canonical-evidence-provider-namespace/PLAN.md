---
status: in_progress
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Canonical community evidence provider namespace

## Scope

Make `stable_evidence_key()` use the same catalog-to-scan provider namespace
normalization as the community evidence resolver. This prevents `screenscraper`
and `ss` spellings from creating independent evidence for the same provider
target while retaining the external spelling as stored catalog provenance.

## Steps

1. Normalize the provider namespace only in the semantic evidence-key material.
2. Retain existing package validation and stored provenance behavior.
3. Run focused Python compilation, scoped Trunk, and whitespace diff validation.

## Documentation

No documentation change is required: `docs/BACKEND_ARCHITECTURE.md` already
states that external `screenscraper` provenance normalizes to the `ss` scan key.
