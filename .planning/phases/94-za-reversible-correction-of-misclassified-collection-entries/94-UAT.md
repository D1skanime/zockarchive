# Phase 94 Dev UAT handoff

Code revision: `468377d110e2233fc1670c3c593b02e0a5c576fc`. This is the code reviewed independently in 94-VERIFICATION.md. The final documentation commit contains no runtime changes. The orchestrator prepares the Dev environment via the authorized Portainer adapter and performs the browser check. No browser, deployment, real NAS or real catalog mutation was performed by this job.

## Isolated prerequisites

Use an isolated synthetic catalog, not the operator's existing library. Seed two users, one platform, two individually identified games with local synthetic files, and a collection containing both. Provide a synthetic save, state, screenshot and note for the first game. Use separate temporary resource and asset roots and fake data only. The job has not created or retained a running UAT stack or fixture, and therefore supplies no new address or port; use the Dev address reported by the authorized UAT preparation. Do not activate correction or suppression.

## Neu/geändert

1. With both users, inspect the same catalog, game details and collection. Confirm both games and their normal relationships are visible, including the first game's note, screenshot and save/state.
2. In the isolated catalog, add and remove a game from the collection, reload and confirm membership and counts. Change a note and create or update a save, state and screenshot; reload and verify content and relationships.
3. Exercise a synthetic save/state filename collision between users. Confirm the other user's file remains unchanged and the conflict is reported. If testing interrupted saves or simultaneous writes, use two sessions only against the isolated fixture and verify that committed data survives and failed operations preserve the prior file.
4. Run a bounded scan against the isolated two-game source. Confirm ordinary publication and conflict reporting continue to work; do not run a full NAS scan or correct any legacy user entry.

## Nur umgestellt, muss aussehen wie vorher

- Catalog list, game details and collections: desktop and mobile, normal visibility, counts and navigation.
- Save, state and gallery controls: desktop and mobile, existing data and usual permissions.

The human performs the visual comparison; this job did not open a browser or produce screenshots. Future correction preview, confirmation and undo are not implemented in this phase. MySQL and exhaustive readers, external file writers and foreign sessions remain unproven. Filesystem and database are not a single atomic transaction; an unconfirmed commit or crash may leave an orphan. Legacy Asset cleanup is deliberately conservative.
