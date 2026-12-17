# Phase 76 Root Live-UAT

Use the normal Portainer-backed development environment. Do not create or
retain an isolated stack for this phase. Historical data should be read first;
the requested Diablo IV ROM25 entries are not assumed by this record.

## Neu/geändert

1. Open a game with one standard-download history entry. Confirm `An Browser
   übergeben` appears once for that file, not also as an identical order tag.
2. Open a game with multiple history entries. Confirm the game grouping,
   filenames, sizes and individual states remain understandable without a
   repeated aggregate handoff label.
3. Remove one inactive entry in the game's Download tab. Reload and navigate
   away/back: it remains absent. Confirm the matching global Download overview
   has the same result.
4. Repeat removal from the global overview and confirm the matching game tab
   updates after navigation/reload. Verify the existing `Downloadliste leeren`
   behavior still removes only eligible history.
5. For an active server claim, confirm no individual removal is offered and
   that the action does not claim to cancel a browser download. Check responsive
   placement at desktop and mobile widths.

## Nur umgestellt, muss aussehen wie vorher

None. The changed shared projection is covered by the feature checks above.

## Grenzen

Do not infer local browser completion, stored browser files, checksum success
or native cancellation from this UI. The phase neither deletes original data
nor changes a native download already handed to the browser.
