---
quick: 261231-16o
status: planned
---
# Restore backend startup imports

1. Inventory imports and module attributes of the extracted scan, storage and identity modules, including the complete startup import graph.
2. Restore the required stable import surface without changing permissions, fences or behavior.
3. Verify the actual backend main and startup import graph in the existing ZA container, plus focused static checks; do not run tests or suites. Record the bounded human Wave 6 retry and commit.
