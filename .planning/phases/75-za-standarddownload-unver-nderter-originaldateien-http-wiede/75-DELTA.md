# Phase 75 adoption delta

## Inspected predecessor

- Branch: `ki/za-261214-59ea`
- Commit: `22b603e113336c69070721505fafbca906ddfe85`
- Commit timestamp: `2026-12-14T16:32:15+00:00`
- Relationship: the Phase 75 base `746efe5723cc24265a3c935907d0dfa1e15c5d86`
  is an ancestor of the inspected predecessor.
- Worktree evidence: the predecessor closure note records a clean worktree at
  that commit. The Phase 75 checkout was clean after the Phase 75 planning
  metadata commit before adoption began.

The predecessor summaries and closure note were reviewed before adoption. They
provide reusable implementation evidence only. They do not make Phase 74, its
browser behavior, or its UAT accepted. In particular, the closure note records
only one confirmed native README download and leaves mobile overflow, native
multi-download behavior, browser resume, Firefox, source-stale handling and
large-file proof open.

## Adopted connected sequence

The following predecessor commits were cherry-picked in dependency order. The
new commit IDs are intentionally not treated as historical acceptance records.

| Predecessor commit | Purpose |
| --- | --- |
| `2774226d1`, `124e9945e`, `0fe109e5e` | Durable source-version and block evidence with atomic publication |
| `86b4bd6bc`, `ebba768c4` | Immutable original-file plans and bounded transfer planning |
| `c6cb288c8`, `28ed07dda`, `154ba7e3d` | Block-aware delivery and version-bound access |
| `03f0a2253`, `13621df7a` | User-scoped durable orders, attempts and v2 lifecycle projection |
| `c759826b2`, `950d1d561`, `a23b4f4cd` | Honest native handoff plus retained, renewal-required enhanced compatibility |
| `f3d4423f4` | Existing global and game-level order projection |
| `c7718d5b3`, `fe5434fbf` | Required module decomposition for the adopted order and manifest code |
| `37325ea5a`, `9476a9ec1`, `978f223fc` | Required retry safety, journal transaction integrity and compatible projection fixes |

## Deliberate conflict resolutions

- Preserved the current GSD state and Phase 75 planning metadata. Historical
  Phase 74 plans, summaries, verification text and quick-task records were not
  imported.
- Preserved the current router facade and route layout. The download-module
  decomposition was adopted without importing an unrelated historical router
  split.
- Preserved the current documentation layout where retired documents no longer
  exist. The relevant immutable-order and v2 lifecycle ownership text was
  merged into the current architecture documents.

## Boundaries retained for later plans

- Enhanced browser storage remains compatibility-only. It is not extended or
  presented as the Phase 75 standard mode.
- No desktop client, browser integration, fixture environment, test suite or
  browser UAT was adopted or run.
- The individual standard-file HTTP contract and truthful responsive UI remain
  follow-up plan work. Their browser-only claims remain unverified.
