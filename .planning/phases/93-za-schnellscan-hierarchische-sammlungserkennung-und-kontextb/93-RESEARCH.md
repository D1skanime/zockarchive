# Phase 93: Hierarchical collection detection - Research

**Scope update:** The owner deferred reversible legacy correction to a separate follow-up. References to implementing correction and rollback below are historical research, not Phase 93 requirements. Phase 93 protects potentially consolidated records. Contextual learning remains a later follow-up.

<user_constraints>
## User Constraints (from CONTEXT.md)

## Implementation Decisions

- The mapping root is the authority boundary; source storage is read-only. Classify structure before provider search and existing learning, without teaching from repeated folder choices.
- Support direct ROMs and arbitrary nested collection and organizational folders. Preserve true multidisc and multifile groups, valid playlists/descriptors, PS3 folders and PC installers with payload. Classification is collection, single game, or uncertain with a reason; neither names nor file counts alone decide.
- Use safe bounded traversal, resumable partial inventories and stable mapping-relative identities. Never interpret an incomplete inventory as missing games. Preview, counts, selection and scan share classification and identity; unchanged decisions and subtrees should be reused and structural changes reconsidered.
- Present uncertain structures through existing protected review/mapping flow with collection, single game and later choices, reason and effect. Confirmations and revocations are idempotent and scoped to the binding and structure; no bulk identity confirmations. Regions are separate, folder names alone do not establish region.
- Protect incorrectly consolidated existing entries and all their metadata and user data against automatic splitting or replacement; reversible correction is deferred. Same filenames in distinct folders must remain distinct.
- No live external provider calls; no library full scan, NAS mutation, release, merge or push. Dev acceptance is owned by the human: real GB root, limited sample including arbitrary/nested folder names, and separate real multidisc game. User explicitly authorized read-only NAS for that acceptance. No new tests before live acceptance; existing directly affected checks may run at wave boundaries. No full suites.
- Each visible new or changed component has a story in the same plan; page stories use the actual v2 view under Im Einsatz and cover desktop, tablet and mobile. Order waves as primitives, composites, pages when applicable. Count stories after every wave and document them in WAVE checks. Each plan has a fresh gsd-executor; no background agents.
- Document the domain contracts, architecture, UAT steps, resource budgets and remaining limitations. No claims without evidence. At most eight executable plans; if not feasible, stop and propose another split.

### Agent discretion

Choose technical details using existing storage, inventory, scan and review contracts. Prefer bounded conservative outcomes for conflicting or insufficient evidence.

## Deferred Ideas

Context-derived learning transfer, evidence provenance and Intelligence Center learning presentation are a separate follow-up based on accepted hierarchical detection. Trained model candidate and integrated validation follow afterward.

</user_constraints>

## Summary

**Confidence:** HIGH for current code paths, MEDIUM for implementation details requiring integration. **Research date:** 2026-12-30. [VERIFIED: repository files]

Use a single mapping-bound structural inventory before identification; feed preview, count, selection and execution from it, and retain incomplete status all the way to missing-game reconciliation. Extend the existing collection policy rather than inventing a second lifecycle. [VERIFIED: backend/handler/scan_mapping_inventory.py, backend/handler/scan_collection_discovery.py]

The existing promotion is a selected-child operation that retires an indexed parent and retains bounded audit, not a general folder-classification or verified undo facility. Do not invoke this promotion to correct existing entries in Phase 93; correction requires a separate follow-up. [VERIFIED: backend/handler/scan_collection_finalize.py, backend/handler/scan_collection_policy.py]

## Project Constraints (from AGENTS.md)

Work on the canonical Linux checkout and assigned branch; preserve other work. Source archive remains read-only, no external providers, full scans, merge, push, release or direct Team4S actions. Follow CLAUDE.md backend and v2 focused skills, documentation and code decomposition rules; new runtime files target <=500 logical lines and no new file >1000. Backend owns OpenAPI and generated frontend types. Stories accompany visible changes in their wave, including actual v2 page under Im Einsatz. No new tests before human acceptance; existing targeted checks and typecheck/lint/build are allowed. Human owns browser and limited read-only Dev NAS UAT. [VERIFIED: AGENTS.md, CLAUDE.md, 93-CONTEXT.md, user instructions]

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Read-only mapping traversal and grouping | Backend | Filesystem | Enforce the validated binding and shared interpretation before identity. |
| Confirmations, revocation, protected existing entries | Backend and database | Frontend | Reuse write fences and scoped protected operations; persist evidence and audit. |
| Preview, counts, scope | Backend | Frontend | One authoritative inventory contract, with incomplete state exposed. |
| Ambiguity review | Frontend | Backend | Present reason and consequences; protected mutations remain server-side. |

[VERIFIED: backend/handler/storage/read_context.py, backend/handler/scan_collection_policy.py, frontend/src/v2/views/Scan.vue]

## Standard Stack

Use the repository's existing Python/FastAPI/SQLAlchemy/Alembic backend and Vue/TypeScript/Vuetify v2 frontend, existing migration and OpenAPI generation workflows. No additional packages are recommended or required by this research. Versions are project-managed, not changed here. [VERIFIED: CLAUDE.md, backend/pyproject.toml, frontend/package.json]

## Architecture Patterns

```text
mapping + revision -> bounded read-only inventory -> classification + reason
 -> uncertain review / explicit scoped decision
 -> complete or resumable candidate snapshot -> preview / selection / count / scan
 -> qualified per-game identity -> existing provider and learning paths
 -> fenced publication with protected existing entries
```

### Existing seams and required work

- `FSRomsHandler.get_roms` creates flat files plus nested directories and applies Dreamcast archive grouping; `count_roms` separately repeats basic grouping. `collection_inventory` only expands explicitly recorded collection folders, reads direct children, creates nested children and skips missing folders; it caps decisions at 256 and children at 4096. Do not mistake either cap for a complete inventory. [VERIFIED: backend/handler/filesystem/roms_handler.py, backend/handler/scan_collection_discovery.py]
- `prepare_mapping_inventory` calls `mark_missing_roms` when scope is absent. A partial, unreadable, budget-limited or stale hierarchical inventory must block missing marking for uncovered scope, including parents filtered out by classification. Preserve mapping-relative full paths as identities, not basename-only keys. [VERIFIED: backend/handler/scan_mapping_inventory.py]
- Use `MappingReadContext(mapping_id, expected_revision)` with `StorageOperation.SCAN` and safe resolver at every directory access. The mapping binding includes storage root and mapping-relative path; existing collection rows verify both digest and plain values to detect collision. Revalidate on resumed work and before mutation. [VERIFIED: backend/handler/scan_collection_discovery.py, backend/handler/scan_collection_policy.py, backend/handler/storage/read_context.py]
- `InventoryEvidence` already has completeness, observations, version and digest; its comparison rejects incomplete or mismatched classifier versions. Reuse the existing freshness and operation checkpoint infrastructure where applicable, while adding subtree-level resumability and structurally sensitive decision evidence deliberately. No assumption that a cached root proves all descendants unchanged. [VERIFIED: backend/handler/scan_inventory_contracts.py, backend/handler/scan_operation_checkpoint.py]
- Existing `ScanCollectionFolder` requires parent ROM, selected child, actor, operation and audit. Ordinary new folders and single-game/later decisions do not satisfy that contract without extension or a separate clearly related decision model. Store same-folder scope, binding, structure fingerprint, provenance and revocation; replay must not create learning evidence. [VERIFIED: backend/models/scan_collection.py, backend/handler/scan_collection_finalize.py]
- Existing promotion locks mapping and parent, validates incarnation and child files, audits user relations, retires through catalog lifecycle and publishes under a checked scan write. Its cleanup and 128 KiB / 1000-row audit limits are essential error paths. Preserve these existing entries without promotion or retirement; restoration belongs to the deferred follow-up. [VERIFIED: backend/handler/scan_collection_finalize.py]
- Existing selection entry point `PcSubfolderScanDialog.vue` sends `collectionPromotion` through `useScanView` and operations adapter. Inspect its actual callers before changing shared UI; use v2 primitives, separate feature component and story, and an actual Scan view page story. Existing intelligence review APIs may be relevant but do not assume they can represent structural cases without extension. [VERIFIED: frontend/src/v2/components/Scan/PcSubfolderScanDialog.vue, frontend/src/v2/composables/useScanView/index.ts, frontend/src/v2/data/operations.ts]

## Don't Hand-Roll

| Problem | Existing owner | Planner instruction |
|---|---|---|
| Mapping containment, revision and read policy | MappingReadContext and storage resolver | Reuse on all traversal and resume. |
| Scan operation lifecycle and write fencing | scan operation checkpoint and scan write fence | Extend, do not add an independent executor. |
| Existing disc grouping | filesystem/disc_grouping.py | Preserve its Dreamcast-specific rules; assess playlist/descriptor behavior separately. |
| Parent catalog retirement | scan_collection_finalize and CatalogLifecycleHandler | Do not retire existing consolidated parents; preserve existing transaction and audit contracts. |
| i18n, primitives, protected routes | Existing v2 lib, locales and backend route decorators | Follow existing contracts and generated types. |

[VERIFIED: named repository files]

## Common Pitfalls

- **Traversal guessed from names or counts:** do not automatically split a folder just because it contains multiple files or a region-like name; distinguish credible independent primaries from descriptor/payload groups and return uncertain for conflict. The existing Dreamcast grouper is platform-specific, so it does not establish general M3U/CUE/GDI/PS3/PC protection. [VERIFIED: backend/handler/filesystem/disc_grouping.py]
- **Unsafe or incomplete scope:** a disappeared path, symlink escape, changed binding, pagination or budget stop is not proof of deletion. Persist explicit completeness and do not mark missing outside a completed authoritative inventory. [VERIFIED: backend/handler/scan_mapping_inventory.py, backend/handler/scan_inventory_contracts.py]
- **Path collision:** collection discovery generates a logical parent path while the underlying identity needs both full mapping-relative parent and filename. Same basename across directories must not collapse in selection, checkpoints or reconciliation. Inspect cursor and uniqueness constraints before changing those paths. [VERIFIED: backend/handler/scan_collection_discovery.py, backend/handler/scan_collection_finalize.py]
- **Existing-record protection:** retained audit does not prove undo. Preserve existing parents and associated data without automatic splitting; correction is deferred. [VERIFIED: backend/handler/scan_collection_finalize.py, backend/handler/scan_collection_policy.py]
- **Reuse overclaim:** per-game evidence is advisory and versioned; repeated folder confirmations are not independent learning observations. Avoid full rehash/provider work on unchanged candidates, but identify an explicit freshness proof for changed subtrees. [VERIFIED: backend/handler/scan_inventory_contracts.py, 93-CONTEXT.md]
- **Region conflation:** folder classification and region attribution are separate; a regional-looking container alone is not region evidence. [VERIFIED: 93-CONTEXT.md]

## Validation Architecture

The current config enables Nyquist, but the user's explicit ordering prohibits authoring new tests before UAT and delegates full suites to ki-run. Design targeted test cases now, execute existing directly affected cases and technical checks at each wave; record actual commands, commit, results, dependencies, deferred checks and Storybook counts in WAVE-N-CHECKS.md. No browser or Storybook session by this agent. [VERIFIED: .planning/config.json, user instructions]

| Behavior | Pre-UAT evidence | Post-acceptance test intent |
|---|---|---|
| Arbitrary names, direct and nested ROMs, equal basenames | Existing targeted checks and small isolated probes | Structural classifier, inventory and mapping identity tests. |
| CUE/GDI/M3U, multi-disc, PS3 and PC payload | Existing affected grouping and inventory checks | Positive and conflicting grouping fixtures. |
| Incomplete and changed inventory, replay, revocation | Existing targeted checks and code-level probes | Scoped invalidation, no missing-marking, idempotence and conflict tests. |
| Existing entry protection | Existing lifecycle checks and bounded overlap probes | Retained metadata/user data, conflict and manually curated entry safety. |
| UI | Typecheck, lint, build, story count | Human Dev UAT; new automated behavior tests after explicit authorization. |

Prepare targeted commands based on actual existing tests; no invented passing result. Human UAT must use real GB root read-only and a bounded sample including arbitrary/nested names and separate multidisc, plus ambiguity decisions and safe observation of protected legacy entries; no library-wide scan. [VERIFIED: 93-CONTEXT.md]

## Security Domain

Protect both review and mutation using existing scope-checked routes, mapping ownership/revision and write fence. Reject traversal and symlink escapes at the existing storage boundary, use normalized relative paths, validate expected evidence before confirmation/reversal, and never emit local names or paths into community exports. Resource budgets must return explicit incomplete status and continuation rather than silently dropping candidates. [VERIFIED: backend/handler/storage/read_context.py, backend/handler/scan_collection_policy.py, 93-CONTEXT.md]

## Resolved planning questions

- The scan-specific protected inventory endpoint in plan 05 supplies the immutable snapshot identity used through selection, checkpoint and execution in plans 04 and 07. Storage administration preview remains unchanged.
- Plan 01 specifies bounded safe descriptor handling. Plan 03 specifies persistent bounded continuation and freshness revalidation; directory timestamps alone never prove subtree freshness. Reversible correction is outside this phase.

## Sources

- [Repository guide](../../../CLAUDE.md), [Phase context](93-CONTEXT.md).
- `backend/handler/scan_collection_discovery.py`, `scan_collection_policy.py`, `scan_collection_finalize.py`, `scan_mapping_inventory.py`, `scan_inventory_contracts.py`.
- `backend/handler/filesystem/roms_handler.py`, `disc_grouping.py`, `backend/models/scan_collection.py`.
- `frontend/src/v2/components/Scan/PcSubfolderScanDialog.vue`, `frontend/src/v2/composables/useScanView/index.ts`, `frontend/src/v2/data/operations.ts`.

**Assumptions:** None presented as verified. No external documentation or dependencies needed for repository-specific seam discovery.
