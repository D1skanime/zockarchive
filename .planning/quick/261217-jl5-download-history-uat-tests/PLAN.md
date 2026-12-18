---
quick_id: 261217-jl5
status: complete
---

# Add accepted download-history behavior tests

## Goal

Protect the accepted native-handoff history removal contract without browser
automation: unknown native handoffs are removable, other in-progress or
ordinary failed entries are not, and reusing a partially hidden order returns
every immutable manifest plan entry.

## Implementation

1. Add endpoint-level lifecycle tests using the real order handler and
   persistence fixtures for the allowed native-handoff path and protected
   queued, active, and ordinary-failure paths.
2. Assert that a reused partially hidden order exposes both plan entries and
   can claim the previously hidden native-handoff entry again.
3. Run only the directly affected endpoint test file, then record results.

## Verification

- `uv run --project backend python backend/tools/phase34.py backend --timeout 180 tests/endpoints/test_download_transfers.py` passed 17 tests in the disposable MariaDB harness.
- `trunk check backend/tests/endpoints/test_download_transfers.py` passed.
