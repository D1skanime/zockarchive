# GameDB-PS3 serial index

`ps3_serial_index.json` is a normalized copy of the `PS3.titles.json` release
from [niemasd/GameDB-PS3](https://github.com/niemasd/GameDB-PS3), release
`2025-07-17_21-26-13`. It was retrieved on 2026-12-03 from the release asset,
whose SHA-256 was `98901ee961410df7557eae9f6a73eaa7310f955527916d1a2749e37e4b4317c3`.

The source maps hyphenated PS3 serials to titles. This fixture removes only the
hyphen from each key and wraps each title as `{ "title": "..." }` so it can use
the existing Sony-index cache. No title, region, provider ID, artwork, or media
is inferred from it. It is only a local fallback search term after the existing
exact ScreenScraper serial lookup has no result.

GameDB-PS3 is licensed under GNU GPL v3.0 or later. Its verbatim license text
is included as `ps3_serial_index.LICENSE`. GameDB-PS3 credits MiSTer Addons and
Redump as data sources. Their rights and terms are not replaced by the GPL;
this project does not redistribute any images or media from them. Updates must
record the release tag, source URL, checksum, attribution, and license text in
this file before replacing the fixture.
