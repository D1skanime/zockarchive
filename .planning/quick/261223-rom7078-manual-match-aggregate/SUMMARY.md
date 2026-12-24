---
status: complete
---

# Quick task: Manual-match response aggregate

The manual-match endpoint now reloads its standard detailed ROM aggregate after
media publication and automatic selection complete, before serializing the PUT
response.

## Cause and correction

`initialize_owned_media_selection()` correctly returns a locked, media-focused
aggregate. `DetailedRomSchema` also needs `rom_users`; serializing that narrow
instance raised the intentional `lazy=raise` guard. The endpoint now calls the
existing `db_rom_handler.get_rom(id)` detail loader only after every mutation
and side effect succeeds. The guard remains enabled, and persisted metadata,
media intent, original filename, and learning confirmation are untouched.

The existing learning repository independently deduplicates an active
confirmation by ROM, normalized source context, provider, and target. A retry
after the former response-only HTTP 500 therefore does not create a second
active learning signal.

## Separate candidate-detail finding

This is independent of the PUT failure. The search response model carries both
`igdb_id` and `summary`, and the IGDB builder supplies both when returned by
IGDB. The match-detail templates render a non-empty summary, but only render a
provider ID link for SteamGridDB, not IGDB. If the observed Asterix result still
has no description, the next UAT should distinguish an empty provider summary
from that independent UI presentation gap. No external provider was called and
no UI behavior was changed in this backend repair.

## Verification

- `PYTHONPYCACHEPREFIX=/tmp/za-261223-pycache python3 -m py_compile` passed for
  the touched manual-match response path and associated media modules.
- `git diff --check` passed.
- No tests, test suites, database reads, provider requests, browser checks, or
  running-service changes were performed. Browser UAT remains open under the
  repository rule.

## Commit

- `ce69d7bba fix: Detailaggregat nach Medienzuordnung neu laden`

## UAT status

Open: repeat the ROM7078 manual IGDB confirmation only after checking its
persisted state in the existing Dev UI. Verify the response succeeds and the
original filename remains unchanged. The media-selection UAT cases remain open.
