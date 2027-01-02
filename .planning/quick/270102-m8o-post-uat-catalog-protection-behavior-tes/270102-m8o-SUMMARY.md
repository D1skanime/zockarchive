---
phase: quick-270102-m8o
plan: 01
status: complete
---
# Post-UAT catalog protection tests

Added direct handler tests for reuse of multiple resume entries, rejection of a replaced ROM incarnation, fresh database evidence after changed ROM values, changed source identity or a competing insert, unchanged evidence, canonical locking of a reversed two-source batch, and strict lock diagnostic normalization and mode checks.

The resume orchestration test substitutes batch preparation; the database tests exercise real source identity and lock code. The pre-existing isolated real RQ UAT remains the evidence for actual wait, commit and rollback races. No production or domain documentation changed.

## Verification

- Isolated Phase 34 MariaDB profile: initial targeted run of the new file and `test_scan_operation_checkpoint.py` had 16 passing cases and one failure caused by the test fixture updating `fs_name` without its derived key. The fixture was corrected to use the actual ROM update handler. Only the two affected value/identity cases were rerun and passed; the subsequently added reversed-batch case passed separately. All 12 new cases and all 6 existing checkpoint cases have passing evidence.
- `trunk check backend/tests/handler/test_catalog_source_post_uat.py`: passed; commit hook passed. Three existing SQLAlchemy/Alembic warnings occurred in the isolated profile.
- No full suite, external service, NAS or shared development database was used. Temporary containers were removed.

Test commit: `a833666e5`.
