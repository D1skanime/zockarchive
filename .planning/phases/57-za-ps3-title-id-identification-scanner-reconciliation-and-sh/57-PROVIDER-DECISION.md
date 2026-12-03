# Phase 57 Provider Decision

GameDB-PS3 `PS3.titles.json` release `2025-07-17_21-26-13` is bundled as the
normalized, local `ps3_serial_index.json` fixture. Its GPL-3.0 text, source
release, SHA-256, GameDB attribution, and the upstream MiSTer Addons/Redump
source caveat are retained beside that file. The index is loaded through the
existing Sony fixture cache. It has no unattended updater and is only a title
fallback after the existing exact ScreenScraper serial request misses.

This phase reuses the existing ScreenScraper serial request. GameTDB and RPCS3
remain out of scope. Metadata Title-IDs are never catalog merge keys: scanner
reconnection continues to require its existing path, mapping, missing-state and
complete-hash proof. No provider credentials or response payloads are recorded
here.
