---
task: 261230-v4m
status: complete
---

# MariaDB scan slot self-lock

The scan transaction had already locked the active slot when inventory mapping
validation opened a second fenced session. On MariaDB the second connection
waited for the first connection's lock. Inventory, review, conflict and
publication checks now reuse their owning session for mapping validation and
first-use marks. A current locking mapping read retains revision authority for
the transaction; the scan fence and existing actor, generation and source
checks remain in force. The transaction contract is documented in the backend
architecture. No schema, API or user interface changed.

An isolated MariaDB 11.3.2 probe executed the actual `run_scan_operation`,
durable repository claim, fenced snapshot, candidate lookup and publication
write guard with one GB file. It reached exactly one candidate and completed;
the completed attempt was subsequently rejected by the fence. The probe used
an isolated temporary database and fixture, a substituted filesystem access
adapter and a downstream scanner stub, so it does not prove a real NAS scan or
metadata recognition. No provider was contacted. Probe source:
`$TMPDIR/mariadb_worker_v4m_probe.py` (temporary, no stored credentials).

`trunk check` on changed files, Python compilation and `git diff --check` passed.
No new permanent tests or test suite were run before live acceptance. Existing
Saturn preview, decision reuse and revocation remain accepted evidence. The two
GB file scans still require the human's bounded Dev check.
