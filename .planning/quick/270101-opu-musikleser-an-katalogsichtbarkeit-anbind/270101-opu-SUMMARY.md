---
status: complete
phase: 95
plan: quick-270101-opu
---

# Music catalog visibility

The shared music filter now applies the public ROM predicate to track and facet queries, including counts. The current unrestricted predicate preserves existing results; physical scan readers are unchanged and both activation guards remain closed.

The adapted temporary Wave 8 SQLite probe exercised actual handlers with invented ROMs 11 and 12. Unrestricted tracks and all four facets returned both entries; an injected exclusion of ROM 12 returned only 11 and its artist, album, genre and year. Existing metadata, hash and screenshot checks also passed. The schema is synthetic, not a migrated supported database. The first probe attempt compared SQLite text years to integers; normalizing the assertion fixed the probe, not product code. Two existing SQLAlchemy relationship warnings appeared.

`trunk check backend/handler/database/roms_music_filter.py docs/BACKEND_ARCHITECTURE.md` passed after formatting. No permanent tests were added.
