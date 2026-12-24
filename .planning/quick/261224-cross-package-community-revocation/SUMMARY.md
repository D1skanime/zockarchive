---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Cross-package community revocation summary

Active catalog withdrawals now derive their suppression set from the same
package-independent upstream correlation key used for community-evidence
deduplication. A semantically identical active copy in a second package is
therefore excluded even if the withdrawal arrived before that copy. A record
must still prove that its package-local withdrawal key aliases its described
evidence; unrelated evidence with a different identity, provider target,
context, provenance, or revision remains available. Generation activation and
rollback stay package-local.

Verification passed: focused `uv run python -m compileall`, scoped `trunk
check`, and `git diff --check`. No tests, runtime, browser, provider, database,
Docker, NAS, Portainer, deployment, merge, push, or release action ran.
