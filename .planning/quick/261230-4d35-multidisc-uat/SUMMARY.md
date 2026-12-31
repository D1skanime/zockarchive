---
status: complete
job: 261230-4d35
phase: 93
---

# Real multidisc scope for Dev acceptance

Sega Saturn is already mapped, mapping 12 revision 1, on read-only storage root 1. Scope the inventory to `Panzer.Dragoon.Saga.EUR.SATURN-d1sk`. A read-only listing found AZEL_1 through AZEL_4, each with BIN, BWT and CUE; each CUE references its matching BIN. This is a single existing game folder, with four independently described discs. No mapping or media was changed. Do not inventory the platform root or scan unrelated games.

An isolated structural probe of four CUE/BIN/BWT sets returned `uncertain / mixed_descriptor_groups` in the pure classifier. The incremental inventory now distinguishes fully observed, disjoint descriptor groups plus extra files: it still asks for a local decision, but permits explicit confirmation as one game. Overlapping, missing or unsafe descriptor evidence remains blocked. A stubbed branch probe checked these boundaries; real Saturn preview, confirmation, reuse and execution remain unverified until Dev UAT. No automatic grouping is inferred from numbered names.

An isolated SQLite and temporary-file probe exercised the actual bounded inventory, review decision, fresh inventory and filesystem ROM-file discovery with four invented CUE/BIN/BWT sets. The first inventory yielded one `possible_multidisc` review with twelve entries. Explicit `single_game` confirmation followed by a fresh inventory yielded exactly one nested candidate, with all twelve files discovered and only one decision event. A pre-existing child catalog entry produced `conflict`; adding a file required review again. The probe substituted storage health and mapping access for its temporary writable fixture and used no network, browser, NAS or actual scan operation. It is not a Dev acceptance or regression-suite result.

The two reported Dreamcast archives are present in the mapped root, which also contains unrelated games. The existing pure grouping function returned one two-source group for those names, one single for the incomplete set, and a separate unrelated single for a mixed list. This does not establish that the incremental inventory publishes the mixed root as one group. Its conservative uncertainty remains expected; do not force a root-wide grouping.

An additional read-only inspection found the reported Final Fantasy VII folder with three numbered ISOs and an ICO. PS1 has no active mapping or platform row in this Dev catalog. Its configuration was not changed. No external service, browser, full scan, new test, or release was used.
