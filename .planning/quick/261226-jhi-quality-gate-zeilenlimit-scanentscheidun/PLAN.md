---
quick_id: 261226-jhi
status: complete
---

# Quick task: Restore scan decision resolver line limit

## Cause

Phase 86 added immutable scan-decision contracts to the resolver, increasing it
from 436 to 513 lines and exceeding the 450-line repository limit.

## Task

Extract the immutable decision data contracts into a focused sibling module,
leaving resolver orchestration and ranking policy in `scan_decision.py`.

## Verification

- `scan_decision.py` is at most 450 lines.
- Focused compile and Trunk checks pass.
- No tests are added or run before UAT.
