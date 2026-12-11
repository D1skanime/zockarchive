---
status: complete
---

# Files tab panel-height repair

The reported Files tab rows were already loaded but placed below a collapsed
one-pixel detail panel. `FilesTab` no longer uses absolute positioning and
therefore contributes its intrinsic height to the existing detail panel. No
fetch, data, scan, download or button behavior changed.

Focused Trunk, frontend typecheck and production build passed. The build has
only pre-existing third-party `:deep` and bundle-size warnings. No test suite
or browser automation ran before live UAT.
