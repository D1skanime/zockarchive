---
quick_id: 261205-gate09-igdb-media-union
title: Align the IGDB producer with the legacy media response union
status: complete
created: 2026-12-05
scope: phase59-gate09-type-contract
depends_on:
  - 261205-gate08-regression-contracts
---

# Gate 09 IGDB media union

1. Confirm the Gate 09 error is list invariance after the accepted legacy
   URL-or-native-ID response compatibility contract, not a provider-output
   behaviour defect.
2. Type the current IGDB producer's native-ID entries as the shared union
   value while retaining its existing native-ID runtime output.
3. Run the scoped Trunk check only, record the result in STATE and this quick
   summary, then commit the focused repair.
