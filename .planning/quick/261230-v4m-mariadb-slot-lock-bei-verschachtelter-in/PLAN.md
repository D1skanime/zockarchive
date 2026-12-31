---
type: quick
status: in_progress
---

# Repair nested scan transaction lock

Trace the MariaDB worker self-lock and keep mapping reads and first-use marks in the owning transaction without weakening the scan fence or inventory checks. Verify the real worker path against an isolated MariaDB, with no external providers or persistent test suite. Document the transaction invariant and the result; preserve unrelated work.
