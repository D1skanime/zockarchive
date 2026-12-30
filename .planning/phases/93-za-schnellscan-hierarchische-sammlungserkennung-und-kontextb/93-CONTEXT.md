# Phase 93: Hierarchical collection detection - Context

**Gathered:** 2026-12-30
**Status:** Ready for planning
**Job ID:** 261230-4d35
**Phase directory:** `.planning/phases/93-za-schnellscan-hierarchische-sammlungserkennung-und-kontextb`
**Assignment:** `.planning/ki-run/261230-4d35.json`

<domain>
## Phase Boundary

Implement the first approved follow-up: mapping-bound hierarchical folder detection, shared inventory and quick scan, review of ambiguous folders, and reuse of confirmed decisions for the same unchanged folder. Protect already incorrectly consolidated entries from destructive automatic splitting or replacement. Reversible legacy correction, with preview, preservation and crash recovery, is a separate follow-up after this phase; context-based learning and its evaluation follow afterward. Do not alter Phase 92.
</domain>

<decisions>
## Implementation Decisions

- The mapping root is the authority boundary; source storage is read-only. Classify structure before provider search and existing learning, without teaching from repeated folder choices.
- Support direct ROMs and arbitrary nested collection and organizational folders. Preserve true multidisc and multifile groups, valid playlists/descriptors, PS3 folders and PC installers with payload. Classification is collection, single game, or uncertain with a reason; neither names nor file counts alone decide.
- Use safe bounded traversal, resumable partial inventories and stable mapping-relative identities. Never interpret an incomplete inventory as missing games. Preview, counts, selection and scan share classification and identity; unchanged decisions and subtrees should be reused and structural changes reconsidered.
- Present uncertain structures through existing protected review/mapping flow with collection, single game and later choices, reason and effect. Confirmations and revocations are idempotent and scoped to the binding and structure; no bulk identity confirmations. Regions are separate, folder names alone do not establish region.
- Protect existing incorrectly consolidated entries and their metadata, user data and media from automatic splitting or destructive changes. Do not implement legacy correction or rollback in this phase. Same filenames in distinct folders must remain distinct.
- No live external provider calls; no library full scan, NAS mutation, release, merge or push. Dev acceptance is owned by the human: real GB root, limited sample including arbitrary/nested folder names, and separate real multidisc game. User explicitly authorized read-only NAS for that acceptance. No new tests before live acceptance; existing directly affected checks may run at wave boundaries. No full suites.
- Each visible new or changed component has a story in the same plan; page stories use the actual v2 view under Im Einsatz and cover desktop, tablet and mobile. Order waves as primitives, composites, pages when applicable. Count stories after every wave and document them in WAVE checks. Each plan has a fresh gsd-executor; no background agents.
- Document the domain contracts, architecture, UAT steps, resource budgets and remaining limitations. No claims without evidence. At most eight executable plans; if not feasible, stop and propose another split.

### Agent discretion

Choose technical details using existing storage, inventory, scan and review contracts. Prefer bounded conservative outcomes for conflicting or insufficient evidence.
</decisions>

<code_context>
## Existing Code Insights

- `backend/handler/scan_collection_discovery.py` inventories direct directory children of explicit mapping-bound collections; it does not generally handle direct files or arbitrary nested collections.
- `backend/models/scan_collection.py` stores an explicit operator decision tied to mapping and a parent record. Reuse its existing policy and lifecycle where applicable.
- `backend/handler/filesystem/roms_handler.py` supplies normal ROM candidates; existing storage read context enforces mapping access. Scan preview, count and execution must converge on one contract.
- `frontend/src/v2/views/Scan.vue` and existing scan components provide the current protected workflow. Check existing primitives and stories before adding visible components; record all users of modified shared components and intended visual impact.
</code_context>

<specifics>
## Specific Ideas

Game Boy root with free or nested regional/neutral folder names and direct ROMs is the motivating example. An actual multidisc game must remain grouped. No inferred region from `DE` alone. Human performs browser and Dev NAS acceptance; give precise bounded instructions.
</specifics>

<deferred>
## Deferred Ideas

First follow-up: reversible correction of existing incorrectly consolidated entries with preview, preservation and recovery. Second follow-up: context-derived learning transfer, evidence provenance and Intelligence Center presentation. Trained model candidate and integrated validation follow afterward.
</deferred>
