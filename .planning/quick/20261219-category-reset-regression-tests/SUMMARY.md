---
id: 20261219-category-reset-regression-tests
status: complete
---

# Category reset regression tests summary

Following Root's accepted Live UAT, focused logic coverage now proves that a
manual Main game override can be reset to the scanner-detected Soundtrack
category without becoming the separate explicit Unassigned choice. The
backend endpoint test verifies the request arguments, persisted null manual
override, and resulting effective category. The frontend API-service test
verifies the three distinct payloads for assignment, explicit Unassigned, and
reset to detection.

Verification was limited to the directly affected tests: `npm run test --
src/services/api/rom.test.ts` passed (4 tests), and the isolated Phase34
MariaDB harness passed the two targeted catalog endpoint cases and cleaned up
its temporary resources. No browser test, snapshot, click simulation, full
suite, deployment, or production/Dev data mutation was performed. The full
regression remains owned by ki-run.
