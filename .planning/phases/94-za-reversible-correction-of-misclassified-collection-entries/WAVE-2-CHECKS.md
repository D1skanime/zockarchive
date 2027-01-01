# Wave 2 checks

Stand: 90c619722, implementation f942a4c13. Scoped Trunk, compileall and diff check passed. An isolated SQLite probe exercised actual get_rom, get_rom_simple, get_roms_by_ids and get_roms_query handlers with ID-only projection, default and synthetic filter; activation guard rejected activation. Details: 94-02-SUMMARY.md. Full hydration, HTTP, search, count, asset, download, collection, scan and cache paths are not proven. Guard is not automatically called because activation does not exist. These gaps block future activation. Wave 1 evidence remains valid.

## Bausteine und Storybook

nichts Sichtbares: dormant backend visibility boundary. `ki-storybook-check za --base main --job 261231-021c --wave 2` reported Storybook vollständig. No stories require human inspection in this wave.
