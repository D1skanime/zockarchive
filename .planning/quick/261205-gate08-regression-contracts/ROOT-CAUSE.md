# Gate 08 root-cause classification

| Failed family | Classification | Evidence | Correction |
| --- | --- | --- | --- |
| `ArtworkSubtab` source assertions | Stale test seam | Artwork mutation logic moved intact into `useArtworkMedia.ts`; the component remains the visual composition owner. | Follow the extraction in source assertions and add direct composable tests for placement, conflict recovery, and mixed upload outcomes. |
| `useGameActions` import failure | Stale partial mock | The router module now also supplies `createRouter`; replacing the whole module removed it. | Preserve the original module and override only `useRouter`. |
| Scan selection tests | Stale test fixture | The scanner refreshes `scannablePlatforms` and resolves the persisted `selection_key`. | Provide a scannable platform with its selection key and refresh stubs, retaining every request assertion. |
| Source-mutation inventories | Stale architectural inventory | Artwork handling is now owned by the extracted composable and logo activation is an existing guarded ROM write route. | Point the inventory to the composable and retain the route's write classification. |
| Locale baseline checks | Expected Phase 59 localization change | All 18 locale `rom` namespaces changed only `owned-media-hint`, `owned-media-image-hint`, and the 12 active-logo/provenance keys. The two hints were deliberately debranded after UAT. | Update only their recorded namespace digests and remove only those two keys from the branded-key allowlist. |
| IGDB handler expectations | Stale test/config seams | Config access moved to `igdb_rom_builder`; normalized artwork has native IDs, is no longer duplicated as a screenshot, and company normalization removes duplicates/blanks. | Patch the current owner and assert the role-aware, deduplicated output. |
| Media-only scan and PC automation tests | Stale test seam | Media scans hydrate separate retained inventories, and automation observes the post-write catalog row. | Mock the inventory refresh path and assert the final returned row plus write-before-observation order. |
| `DetailedRomSchema` URL-only provider media | Product compatibility defect | Previous-main-style persisted metadata stores URL strings, while the new contract accepted only `{id, url}` values and raised validation errors. | Allow the legacy URL value at the shared IGDB response contract boundary, preserve URL-derived suppression identity, and prove detail, update, and scan serialization. |
| Missing `sgdb_id` on a media test ROM | Stale fixture | The refresh now examines the SGDB branch as well as IGDB. | Model the real nullable field, without changing production behaviour. |

The generated OpenAPI client regeneration was attempted through its configured
local endpoint and could not connect because no backend API was running. The
generated `IGDBProviderMedia` union was aligned mechanically with the backend
contract; the subsequent frontend typecheck validates the checked-in client.
