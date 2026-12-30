---
status: complete
---
# Inventory progress after Wave 6 UAT

The entry count is a listing count. It can remain fixed while directory freshness
coverage advances, so the review now explains this and shows validated or
deferred directories against the fixed total during revalidation. This is not a
percentage for the entire inventory and reaching the total does not itself seal
the run. Backend response types were regenerated from the response schema.

An isolated real-file and SQLite probe used 24 separate one-file directories
and the production `validate_one_page` function. Successive bounded batches of
eight yielded 8/24, 16/24 and 24/24 validated with the listing count fixed at
24, followed by `complete`. The coordinator charges 256 budget units for each
validation page, even for a one-file directory. No NAS or external provider
was accessed in this probe.

The Dev database was read without exposing paths or credentials. No runs for
mapping 2, revision 1 were present, so the reported run's phase and progress
cannot be reconstructed and an actual stall cannot be ruled out. UAT must
recheck its status and displayed count on a new bounded run.

Storybook has a revalidation example. The locale parity check reported the
pre-existing missing `folder-review-deferred` key in 16 translations; locale
sort check passed. No browser or test suite was run.
The frontend typecheck exhausted the default Node heap before reporting a result;
the coordinating agent will run the final check with a larger heap.
