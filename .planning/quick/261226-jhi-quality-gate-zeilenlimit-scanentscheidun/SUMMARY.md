---
quick_id: 261226-jhi
status: complete
---

# Quick task summary: Restore scan decision resolver line limit

`scan_decision_models.py` now owns immutable source, target, candidate and
decision contracts. `scan_decision.py` retains the resolver's decision and
ranking policy, reducing it to 413 lines without behavioral changes.

Focused compileall, Trunk and whitespace checks passed. No tests were added or
run.
