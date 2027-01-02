---
status: complete
---

# Exact catalog source wait

The isolated quick-scan fixture now records scan and catalog-holder connection
IDs and matches both InnoDB transactions to the requested and held PRIMARY lock
on the expected logical source digest. The former unrestricted lock-wait count
was insufficient and is explicitly identified as such in Wave 3 evidence.

`python3 backend/tools/za_catalog_source_uat.py` passed both the existing-row
and missing-row cases after this correction. Each matched the exact source lock,
then the committed transaction caused `inventory_conflict_unresolved`; the
expected rows remained, synthetic files were unchanged and isolated resources
were removed. `trunk check backend/tools/za_catalog_source_uat_scenario.py`
passed. See `WAVE-3-CHECKS.md` for bounded transaction IDs and digests.

Collection admission, physical-source race, complete independent scan and the
fixture's rollback/retry cases remain outside this quick correction and open.
