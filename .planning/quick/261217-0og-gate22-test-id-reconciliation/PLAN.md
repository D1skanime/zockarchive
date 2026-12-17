---
quick_id: 261217-0og
job_id: 261214-67de
status: complete
date: 2026-12-17
---

# Gate 22 test-ID reconciliation

1. Compare Gate 22's blocked reports with the retained frontend and pytest
   inventories, including newly added and renamed direct download tests.
2. Collect and run only the affected frontend and backend test files to prove
   their current IDs and results without triggering a complete regression.
3. Preserve the existing regression evidence. ID approval and collection state
   belong only to central ki-run, so record the exact mismatch and required
   central reconciliation instead of modifying product behavior or evidence.
