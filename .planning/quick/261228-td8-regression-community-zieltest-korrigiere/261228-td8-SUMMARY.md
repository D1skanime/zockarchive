---
quick_id: 261228-td8
job_id: 261228-89e0
status: complete
completed: 2026-12-28
---

# Community target regression repair

The failing test called a private resolver method removed when provider target
selection moved into `scan_decision_targets.py`. The production resolver uses
the extracted helper. The test now imports that helper directly with its
original inputs and assertions unchanged; no runtime behavior changed.

The single reported test passed using `pytest --noconftest` and a disposable
`ROMM_BASE_PATH`. The first attempt could not collect the test because the
default application configuration directory was unavailable; no test ran in
that attempt. Scoped Trunk passed. The full regression was not rerun.
