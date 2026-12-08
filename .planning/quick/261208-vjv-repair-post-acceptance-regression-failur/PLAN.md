---
quick_id: 261208-vjv
title: Repair post-acceptance targeted regression failures
status: complete
---

# Plan

1. Restore the dialog language-flow test's direct search-event seam after the
   toolbar extraction, so it verifies the toolbar contract rather than a
   removed internal text-field implementation detail.
2. Align the storage-policy test with the accepted invariant that an unchanged
   cover URL is inert during a metadata-only update, while retaining its
   metadata and owned-resource assertions.
3. Run only the two reported test targets, record the evidence in the Quick
   summary and planning state, and commit the test and planning changes.
