---
quick_id: 261218-m64
job_id: 261218-2915
phase: 77
scope: restore-rom-file-path-import
---

# Quick plan: restore ROM file path import

Restore the standard-library `PurePath` import still required by the existing
mapped-content route helpers. The prior extraction moved only manifest helpers,
not the mapping-path helpers in `files.py`.

## Verification

- targeted Trunk check for the changed backend route
- backend Python compilation and `git diff --check`
- no new tests and no test suite before Live-UAT
