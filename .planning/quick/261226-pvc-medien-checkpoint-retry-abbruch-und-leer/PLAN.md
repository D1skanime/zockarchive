---
quick_id: 261226-pvc
status: complete
---

# Quick task: Keep media checkpoints outside retry observation

Media-publication checkpoint writes re-entered the retry coordinator despite
not being a provider fetch. Keep those facts in the existing item checkpoint
without retry observation, and return an empty Community reference set as open
before ambiguity evaluation. LaunchBox needs its local index/source in UAT;
its `not_attempted` result is not a provider rejection.

Verification is focused compile, Trunk, and whitespace only. No tests, scans,
provider calls, database, NAS, or media mutations run before Root UAT.
