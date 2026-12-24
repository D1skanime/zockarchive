---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
plan: 03
status: complete
wave: 1
---

# Plan 85-03 Summary

## Outcome

ScreenScraper can now use the persisted checksums of an eligible Game Boy,
Game Boy Color, or Game Boy Advance ROM directly inside its captured game
folder. The lookup stays bounded and does not promote arbitrary nested files.

## Implementation

- Added `ss_main_file_candidates.py`, a platform-scoped candidate policy with
  deterministic ordering by direct source file, checksum completeness, and
  relative path. It accepts only direct child `.gb`, `.gbc`, or `.gba` files
  for the mapped folder layouts, caps attempts at four, and retains the prior
  top-level policy for every other platform.
- Replaced ScreenScraper's largest-file shortcut with sequential candidate
  lookup. A successful game stops the sequence; `notgame` is terminal
  non-game, utility, or homebrew evidence, so the title fallback cannot turn
  it into a game or BIOS association.
- Kept raw per-file path and checksum facts available through the scan context,
  and documented the policy, evidence boundary, and non-game behavior in the
  backend architecture guide.

## Verification

- `uv run python -m compileall handler/metadata/ss_main_file_candidates.py
  handler/metadata/ss_handler.py handler/scan_metadata_context.py` passed.
- `trunk check` for the four product files passed with no issues.
- `git diff --check` passed.

No tests, provider calls, browser work, runtime, database, Docker, or NAS
actions were performed before UAT.

## Deferred UAT

The required real GB scan matrix remains deferred to human-authorized UAT:
direct and folder-contained ROMs, multiple candidates, absent checksums, and
the Datenlogger non-game response. The named manual mappings are evidence for
that UAT, not local fixtures or a backup.
