---
quick_id: 261217-jl5
status: complete
---

# Accepted download-history behavior tests

## Result

Added direct endpoint lifecycle coverage for the accepted individual
download-history removal behavior. No product code changed.

## Coverage

- A failed native browser handoff with the explicit unknown-outcome code can be
  hidden from history.
- Recreating the same manifest order restores its hidden entry, returns every
  manifest plan entry, and permits the restored entry to be claimed again.
- Queued entries, active claims, and ordinary failed attempts remain protected
  from individual history removal.

## Verification

- The directly affected endpoint file passed 17 tests in the disposable
  Phase34 MariaDB harness.
- Scoped Trunk checking passed.
- The harness reported clean removal of its containers, volumes, and network.
- No browser automation, snapshots, click simulation, full suite, deployment,
  or product-data mutation ran.
