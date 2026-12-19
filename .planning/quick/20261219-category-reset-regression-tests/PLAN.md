---
id: 20261219-category-reset-regression-tests
status: complete
---

# Category reset regression tests

After approved Live UAT, add focused logic tests for the distinct Unassigned
and reset-to-detection category operations. Cover the existing protected backend
endpoint's persisted state and effective scanner category, plus the frontend
API adapter's request payload. Run only these directly affected tests and keep
production code unchanged unless the tests expose a real behavior defect.
