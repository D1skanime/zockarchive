---
quick: 261231-cin
status: complete
---
# Review 02: folder review and promotion contract

- A reused decision is not returned as an actionable review case while inventory work is pending. Validated choices and file-only classified single-game choices remain reviewable. Classified directories wait for subtree validation. Existing fingerprint, mapping, generation and actor checks remain unchanged.
- Phase 93 CONTEXT and the operator's explicit scope decision defer reversible legacy correction. Existing promotion deletes the parent and is not reversible, so the safety block stays. Authorized requests receive the specific HTTP 409 `collection_correction_unavailable`; DELETE authorization is still checked before idempotent replay. The older authorization regression expects an initial 202 and must be reconciled with the approved contract in the post-UAT regression workflow; no test was changed.
- Isolated SQLite probes exercised the actual review handlers with a saved decision and persisted inventory work: pending hidden, validated shown, stale fingerprint rejected, valid revoke persisted. Mapping, locking, candidate page and filesystem revalidation were substituted; these probes do not establish a real inventory traversal or browser behavior. A direct endpoint `_call` probe returned the explicit 409 and preserved the generic unknown-error response.
- Targeted Trunk checks and Python compilation passed; no new tests, test suite, NAS access, deployment, full scan or external provider calls were performed. Existing test suites and the incompatible legacy authorization case were not run.
- The operator accepted Fear Effect 2 and earlier Wave 6 cases; preserve them. Desktop/mobile browser checking of the new review sequence and API contract is pending on the orchestrator-deployed exact commit. See 93-UAT-HANDOFF.md.
