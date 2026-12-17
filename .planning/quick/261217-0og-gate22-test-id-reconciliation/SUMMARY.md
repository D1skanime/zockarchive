---
quick_id: 261217-0og
job_id: 261214-67de
status: complete
date: 2026-12-17
---

# Gate 22 test-ID reconciliation

## Findings

- Gate 22's frontend block is an inventory admission issue. The retained
  inventory predates these three passing direct UAT tests: global history
  clearing, retry through the public order entry, and stale-manifest error
  propagation.
- The backend collector has not lost tests. Its six missing confirmed IDs are
  exact renames introduced in `63b246da2`, paired with six current IDs:
  `rejects_non_exact_resume_validators_before_opening_transfer[None|*]` became
  `allows_current_or_wildcard_range_preconditions[None|*]`; the empty and
  incomplete selection tests changed from `before_capture` to
  `after_evidence_preparation` (one plus three parametrized IDs).
- Those names accurately reflect the current capture-before-validation
  contract. Reverting names solely to satisfy the inventory would make the
  test intent false, so no tests, assertions, or product code were changed.

## Verification

- `npm exec vitest list` reported all 22 current frontend IDs for the two
  directly affected files.
- `npm exec vitest run` for those files passed 22 tests.
- Isolated MariaDB collection reported 73 current backend IDs for the three
  affected files.
- The same isolated MariaDB run passed all 73 tests. Its cleanup and source
  immutability evidence is retained at
  `tmp/pgdp34-41c3daae291f4267bf2f060451b774b5-83_6jrpz/evidence/`.

## Required central reconciliation

ki-run must admit the three new frontend IDs after their targeted pass and
record the six explicit old-to-new pytest aliases above before it compares
confirmed IDs. The state lives in the central job regression inventory, not
in this ZA checkout. Do not delete or manually rewrite that evidence and do
not use a full-suite fallback.
