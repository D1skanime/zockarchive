---
status: complete
---
# Single-file scan completion

The actual worker reproduced an interrupted operation after a completed item. A narrowed filesystem handler stores a flat file path as `.`, which the catalog conflict checker rejected as ambiguous. The worker then classified the source rejection as worker loss. A dot path is now resolved only through its uniquely mapped ROM source and matching filename. Other ambiguous paths remain conservative. Inventory rejections become blocked source outcomes, while stale attempts remain fenced.

Verification: isolated MariaDB 11.3 with temporary filesystem fixture and external services disabled or substituted; actual mapping, scanner, candidate, item persistence and worker finalization ran. First scan and fresh repeat both persisted completed; one ROM remained and the repeat item referenced the same ID. A late injected inventory rejection produced blocked with its reason; a stale completed attempt was rejected. A parent overlap remained a conflict and an independent source remained new. The probe used a lightweight schema with test-only constraint omissions and a metadata trigger, not the production database. Scoped Trunk checks and Python compilation passed. No new durable tests or live providers were used. Real Dev retest remains outstanding.

## Self-Check: PASSED
