---
quick_id: 261211-rom-refactor-runtime-imports
title: Repair runtime imports after ROM refactor
status: complete
---

# Repair runtime imports after ROM refactor

1. Restore the explicit private-helper imports that the route and database
   modules lost when the ROM monoliths were decomposed. Keep helpers owned by
   their current focused modules.
2. Validate the actual single-file content route and grouped-list database
   query against the running Dev data without mutating the library or starting
   a test suite.
3. Record the concrete repair and verification in the quick summary and state,
   then commit the scoped correction.

## Acceptance criteria

- The ROM content route resolves its Range helper and no longer raises a
  `NameError` for the reported download path.
- Grouped ROM listing resolves its metadata-grouping expression and no longer
  raises a `NameError`.
- No library, media, scan, or provider state changes.
