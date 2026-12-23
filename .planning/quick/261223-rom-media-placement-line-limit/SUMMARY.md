---
status: complete
---

# Quick task: ROM media placement line limit

Extracted pure placement selection helpers into `roms_media_selection_helpers.py`.
`roms_media_placements.py` is now 447 lines. No behavior or tests changed.

Verification: line count and `git diff --check` pass. The local `uv run ruff` command could not start because Ruff is absent from the environment; no test suite was run before live UAT.
