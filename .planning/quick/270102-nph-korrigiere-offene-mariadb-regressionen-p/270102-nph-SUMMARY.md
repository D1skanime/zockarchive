---
phase: quick-270102-nph
plan: 01
status: complete
---
# MariaDB regression fixes

A searched-cover edit now selects READ COMMITTED before SQL and fences changed source identities before locking the ROM. Explicit unmatch mutations use the exclusive owned-writer domain required by their metadata-learning side effect. Concurrent removal accepts an owner already removed while waiting, while still rejecting a changed surviving owner. Existing test fixtures now supply the scan incarnation, complete retry checkpoint, correct filesystem handler and transaction isolation required by the production contract. The duplicate-source assertion expects the explicit catalog conflict. Backend architecture documentation reflects the transaction boundaries.

## Verification

- The preserved initial regression evidence identified 40 new functional failures. A targeted isolated MariaDB rerun initially passed 27 and exposed 13 remaining fixture issues. After correcting the fixtures, all 13 remaining cases passed in targeted runs; a name-by-name comparison against the original failure list found passing evidence for all 40. Four affected scan cases were also rerun after fixture adjustment.
- Twelve existing catalog-protection tests passed separately. Targeted Trunk and the commit hook passed.
- Evidence under the job's `tmp/`: `pgdp34-e6138e0970ee4b06bdc01c8e59663f4c-33jeheg2/evidence/backend.xml`, `pgdp34-c0837ee613be4b9b9d84bcf222a53014-iyriyueo/evidence/backend.xml`, `pgdp34-63e7e2d7476b42c1a1044190bfb58c8a-mk68hkpy/evidence/backend.xml`, and `pgdp34-15cbed95aaf7492fa88bf1c06c61e96a-q687dzwl/evidence/backend.xml`.
- The unrelated scheduler deadline outlier was not rerun. No full suite, external service, NAS, shared catalog or new live acceptance was used.

Implementation commit: `2542374b7`.
