# Phase 66 Plan Check

**Verdict:** BLOCK

## What was checked

- `AGENTS.md`, `CLAUDE.md`, the relevant v2/backend skill contracts, `66-CONTEXT.md`,
  `66-RESEARCH.md`, and all five executable plans.
- Plan structure is mechanically valid: five plans, two complete tasks each, and a
  valid `01 -> {02,03} -> 04 -> 05` dependency graph. This is within the
  eight-plan limit.
- The plans correctly defer tests, Storybook, browser automation, Docker, provider
  traffic, and migration execution. The proposed pre-UAT evidence is limited to
  static generation/typecheck/lint/build work.

## BLOCK findings

### 1. Focus is incorrectly restricted to the currently selected Hero

**Plans:** 66-01, 66-02
**Dimensions:** Context compliance, key links, requirement coverage
**Severity:** BLOCKER

The approved requirement is a durable focal point **per Hero medium**. The editor
is explicitly in `Media > Heroes`, the human will switch Hero images, and each
image must retain its own focus. Plan 66-01 instead requires the handler to find
an "active, owned, Hero-role row", while Plan 66-02 embeds an editor in *each*
Hero card. Consequently editors cannot set the focus of a retained, non-selected
Hero before selecting it, which defeats the per-image workflow and makes the
editor/UI contract contradictory.

**Required revision:** permit a same-ROM, active, owned `HERO` candidate by
`media_id`, regardless of whether it is the currently selected Hero. The renderer
alone reads the selected Hero's stored point. Keep the existing version lock,
`ROMS_WRITE` scope, complete-pair validation, and 404/409 conventions. Update the
backend mutation, its plan truth, and the editor wording accordingly.

### 2. The final required Trunk command names a nonexistent placeholder migration

**Plan:** 66-05, Task 2
**Dimensions:** Task completeness, verification derivation
**Severity:** BLOCKER

The mandatory verification command literally passes
`backend/alembic/versions/016x_add_owned_media_focus.py`. Plan 66-01 deliberately
defers choosing the real Alembic revision until it inspects the current head, so
that path will not exist. `trunk check` will therefore fail before it can validate
the changed migration, even when the implementation is correct.

**Required revision:** make the final targeted Trunk command resolve the actual
new migration path safely (for example via the unique, explicit migration filename
recorded by Plan 66-01), or determine the real revision filename while revising the
plan and use it consistently in plans 01 and 05. Do not replace it with a broad
full-suite command.

### 3. Roadmap state still claims the phase has no goal, requirements, or plans

**Artifact:** `.planning/ROADMAP.md`
**Dimensions:** Requirement coverage, AGENTS.md compliance
**Severity:** BLOCKER

At review time Phase 66 still says `Goal: [To be planned]`, `Requirements: TBD`,
and `Plans: 0 plans`, despite the five submitted plans. This prevents the GSD
workflow from tracing the phase outcome and requirements from its canonical roadmap
record, and violates the job requirement to keep ROADMAP/STATE current.

**Required revision:** register the approved Phase-66 goal, its requirements or
explicit context mapping, plan count/progress, and matching STATE entry before
execution. This must not overwrite another phase's work.

## FLAG findings

### 1. The database invariant is not planned consistently with the migration scope

**Plan:** 66-01, Task 1
**Dimensions:** Task completeness, cross-plan data contract
**Severity:** WARNING

The task demands a model/database invariant for range and all-or-nothing pairs,
but also says the migration may add "only nullable columns". Existing
`RomOwnedMedia` already uses database `CheckConstraint`s. Clarify whether the
complete-pair/range invariant is enforced through cross-dialect check constraints
plus API validation, or explain why the existing authoritative mutation boundary
is the sole allowed writer. The plan must not silently leave partially populated
rows possible through non-route writes.

### 2. OpenAPI generation lacks a defined safe source for the changed contract

**Plan:** 66-01, Task 2
**Dimensions:** Key links, task completeness
**Severity:** WARNING

The task relies on an "existing local development API" after changing the schema,
but gives no precondition or fallback if it is unavailable or has not reloaded the
new route. It may not start Docker or execute migrations. State the permitted
source of the fresh OpenAPI document and the failure path so generated types are
not guessed or hand-edited.

## Coverage after the blockers are fixed

The remaining locked decisions are substantively covered:

- 66-03 covers intrinsic image/WebM measurement, 50/30 defaults, capped stage,
  blurred same-image continuation, the 270px cover token, and no crop masks.
- 66-04 covers the one desktop grid, right-column tabs/panel, left support rail,
  navigation/ratings relocation, no-Hero layout, background layering, seam repair,
  glass navigation, and mobile stacking.
- 66-05 covers current architecture documentation, German split UAT guidance, and
  the required 1366/1920/2560/3440, 1366x768/1920x1080, no-Hero, switching,
  persistence/reset, seam/band, and 390px checks.

No plan introduces the deferred automatic detector, tests, or Storybook work.
After the blockers are revised, re-run this plan check before execution.
