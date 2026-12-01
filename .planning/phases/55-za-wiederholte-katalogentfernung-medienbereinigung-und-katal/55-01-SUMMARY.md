---
phase: 55
plan: 01
status: complete
wave: 1
---

# Lifecycle analysis summary

The production diagnosis is reproduced by source inspection: removal locks and
reuses `RetainedCatalogIdentity`, while `_add_cleanup_intents` inserts a
resource intent whose key only contains that retained ID. A later valid removal
therefore collides with the still-persisted old intent. This is an identity
generation defect, not evidence that a particular historical production row
followed any inferred scan sequence.

The existing cleanup worker is separately fenced by each intent's version and
lease. The safe correction is to retain that fence and make the unique intent
key generation-specific. Existing rows need no migration, reset, deletion, or
completion-state change.

The current scan path first builds the source inventory and marks absent
identities missing, then identifies each entry by mapping-aware logical path or
a unique complete hash tuple. A rename can therefore rebind a missing entry
instead of creating a new one. Display-name parsing and Sony serial preparation
are metadata-query operations only, not identity rules. The reported production
name pairs remain unproven symptom evidence and require a future preview before
any correction.
