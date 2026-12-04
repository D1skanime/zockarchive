---
quick_id: 261204-phase59-gate03-trunk-lint
title: Repair Phase 59 IGDB split lint and typing findings
status: planned
created: 2026-12-04
scope: quality-gate-correction
depends_on:
  - 261204-phase59-gate02-typecheck-and-file-limits
---

# Repair Gate Round 3 without changing IGDB behavior

## Finding and invariant

The Gate Round 2 extraction left its compatibility facade with names imported
only for historical callers and mocks, and crossed untyped provider payload
values into the new focused modules. Trunk therefore reports 40 new issues:
unused facade imports and type errors in the replacement callback, ROM builder,
and search helper. This task restores lint-clean, typed module boundaries only.
It must not change IGDB request fields, matching, metadata normalization,
provider media roles, result ordering, or test/mock import paths.

No tests may be added, modified, or started. Do not run a test suite, browser
automation, provider request, production request, migration, or deployment.
Do not edit `.planning/ROADMAP.md` or pre-existing `.planning/STATE.md` edits.
All touched hand-written runtime modules must remain at or below 450 lines.

## Serial execution plan

### Task 1: Make the IGDB facade compatibility exports explicit and type-safe

**Files:**

- `backend/handler/metadata/igdb_handler.py`
- `backend/handler/metadata/igdb_contracts.py` only if a public type must be
  re-exported from its existing owner
- `backend/handler/metadata/igdb_auth.py` only if its existing public
  `TwitchAuth` export needs to be named by the facade

**Action:** Keep `igdb_handler.py` as the established compatibility import
surface for `IGDBHandler`, `IGDBRom`, `TwitchAuth`, the public contracts,
constants, builder helpers, and search helpers that existing callers or mocks
import from it. Replace the extraction-era unused direct imports with an
intentional, lint-recognized public export contract (an explicit `__all__`,
plus only the imports necessary for those re-exports). Do not remove or rename
an existing facade symbol merely because production code no longer references
it. Ensure internal runtime use continues through the private aliases already
used by the facade.

At the switch-title replacement callback in `IGDBHandler`, give the callback
and its asynchronously returned entry a concrete signature/narrowed local
shape matching the existing title-db formatter contract. Preserve the existing
tuple unpacking, fallback title, description, icon URL, and screenshot behavior
without casts that conceal invalid payload fields.

**Verify:** Run the exact affected Trunk check, or its documented file-scoped
equivalent, for `igdb_handler.py`, `igdb_contracts.py`, and `igdb_auth.py`.
Run Python syntax compilation for changed files and inspect the public imports
used by `backend/tests/handler/metadata/test_igdb_handler.py` without running
that test. Confirm `igdb_handler.py` stays at or below 450 lines.

### Task 2: Type the builder and search boundaries without changing payload semantics

**Files:**

- `backend/handler/metadata/igdb_rom_builder.py`
- `backend/handler/metadata/igdb_search.py`

**Action:** Remove the genuinely unused `MetadataHandler` import from
`igdb_rom_builder.py`. At the IGDB service payload boundaries, introduce only
the narrow typed aliases, `TypeGuard`/`cast`, or `TypedDict`-compatible
normalization needed to prove existing list/dict shapes before they are passed
to `mark_list_expanded`, facet builders, related-game iteration, and the final
`IGDBRom` construction. Keep the provider response structure, optional-field
defaults, locale and related-game selection, and `build_igdb_rom` output
unchanged. Do not broaden values to `Any`, use blanket ignores, or alter the
provider adapter contract.

In `igdb_search.py`, narrow the optional expanded-list payload before calling
`mark_list_expanded` and annotate the iterated element consistently with the
existing `Game` typed client model. Keep title indexing and first-match
selection unchanged.

**Verify:** Run the same file-scoped Trunk check for the builder and search
modules, then Python syntax compilation and `git diff --check`. Confirm both
files remain at or below 450 lines. Do not invoke pytest, Vitest, or any full
suite.

### Task 3: Record and commit the focused gate correction

**Files:**

- `.planning/quick/261204-phase59-gate03-trunk-lint/PLAN.md`
- `.planning/quick/261204-phase59-gate03-trunk-lint/SUMMARY.md`

**Action:** Re-run the documented affected Trunk check after both code tasks,
not the full repository suite. Create `SUMMARY.md` with the Gate Round 3
cause, exact compatibility and type-boundary changes, changed-file line counts,
and actual command outcomes. State explicitly that no tests were changed or
run and that no external service/browser/production access occurred. Inspect
the intended staged diff and commit only the four intended metadata modules
and the quick artifacts with a concise German commit message. Leave unrelated
`ROADMAP.md`/`STATE.md` changes unstaged.

**Verify:** `git diff --check` is clean, the scoped Trunk result contains no
new issue for the four modules, `git status --short` shows only the pre-existing
unrelated planning edits after commit, and `git show --name-only --format=''`
for the commit contains no tests or unrelated planning files.
