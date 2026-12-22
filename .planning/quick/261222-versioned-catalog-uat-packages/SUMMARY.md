---
status: complete
job_id: 261221-5ec6
phase: 83
---
# Provide versioned catalog UAT packages

Added four versioned, deterministic package pairs under
`backend/romm_test/metadata_catalog_dev/catalog_packages`. They contain only
original ZA fixture text and the existing platform-scoped Cyberpunk/Phantom
Liberty identities. The files are visible in `pgdp-dev` and all four pairs pass
strict package validation. Documentation now gives Root the exact manifest and
JSONL upload locations. No Dev bootstrap, startup path, stack, volume, library
record, private value, provider call, browser automation, merge, or push was
changed.
