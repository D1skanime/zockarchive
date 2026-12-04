---
quick_id: 261204-phase59-gsd-workflow-binding
title: Make the Phase 59 job binding visible to the GSD workflow gate
status: planned
created: 2026-12-04
scope: workflow-artifact-correction
depends_on:
  - phase59-08
---

# Bind the Phase 59 GSD context to job 261204-05fc

## Finding

The Phase 59 discussion, plans, summaries, and verification already exist, and
the binding file contains the required `job_id` and `phase_dir`. Both paths are
ignored by the repository-wide `/.planning/` rule, however, so the quality gate
cannot see them in the submitted branch. The context itself names only the
authorized task, not the job identifier verbatim.

## Scope and constraints

Do not change product code, tests, ROADMAP, or unrelated STATE edits. Do not
run any test suite. Preserve the existing Phase 59 lifecycle artifacts and use
the established GSD phase rather than replacing it with another workflow.

## Implementation

1. Add an explicit `Job binding` entry to
   `.planning/phases/59-za-artwork-bernahme-und-veraltete-plattform-im-scanner/59-CONTEXT.md`
   which identifies `261204-05fc`, the exact phase directory, and the already
   completed GSD lifecycle (`discuss`, `plan`, `execute`, `verify`). This is
   provenance only and must not rewrite the existing decisions or claim checks
   that did not run.

2. Confirm the binding payload at `.planning/ki-run/261204-05fc.json` is
   exactly the object with `job_id: "261204-05fc"` and the relative Phase 59
   directory. Force-add only this binding file and the amended Phase 59 context
   with `git add -f`, because `/.planning/` intentionally ignores planning
   artifacts but the quality gate requires these two job-provenance artifacts
   in the branch. Do not force-add all of `.planning/`.

3. Create `SUMMARY.md` in this quick directory. It must record the gate cause,
   exact tracked provenance files, and that no product files, tests, suites,
   ROADMAP, or existing unrelated STATE edits were changed. If the existing
   quick workflow requires a completed-task entry in STATE, update only that
   table row while preserving all pre-existing dirty content; otherwise leave
   STATE untouched.

4. Inspect the staged diff and commit the two provenance artifacts plus this
   quick plan/summary with a concise German workflow-fix message. Do not stage
   any other ignored Phase 59 artifact, nor `.planning/ROADMAP.md` or
   `.planning/STATE.md` unless the narrowly required quick-task row was added.

## Verification

- `git check-ignore -v` demonstrates why explicit force-addition is needed.
- `git show --name-only --format='' HEAD` contains the binding JSON, Phase 59
  context, and this quick plan/summary only (plus a narrowly required STATE
  quick-task row if applicable).
- Read the committed JSON and context entry to confirm the literal job ID and
  the relative `phase_dir` match exactly.
- Do not run tests, suites, provider calls, browser automation, or product
  verification for this workflow-only correction.
