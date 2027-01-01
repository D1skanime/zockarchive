---
phase: 95
plan: quick-270101-opu
type: execute
wave: 1
depends_on: []
---

# Correct music catalog visibility

Apply the existing public ROM predicate to the shared music query filter so both track rows and facets respect the catalog boundary. Preserve the unrestricted policy and physical scan readers. Update the architecture contract. Reuse the isolated Wave 8 probe, run targeted static checks, and record the results without adding permanent tests. Both activation guards stay closed.

The filter module is small and owns the shared music conditions; no further decomposition is needed.
