---
type: quick
slug: gate-lint
status: planned
job_id: 261127-4490
scope: quality-gate-lint-only
files_modified:
  - backend/handler/database/download_manifest_preflight.py
  - backend/tools/phase52_firefox_full_download.mjs
  - backend/tools/phase52_runtime.py
must_haves:
  truths:
    - "The extracted manifest preflight keeps the runtime ZIP-source imports it needs and has no unused imports."
    - "The Firefox runtime evidence script declares its Node process dependency."
    - "The resumable isolated runtime harness uses the system temporary directory and does not assign a bound method dynamically."
    - "The reported changed files have no new Trunk lint or security findings."
---

# Quick Plan: Repair the Phase 52 Trunk Findings

## Objective

Resolve only the eight new lint findings and one new security finding reported
by the Quality Gate for job 261127-4490. Do not change test files, add tests,
run a test suite, weaken lint rules, or alter product behavior.

## Root cause

The Phase 52 extraction left two type-only/runtime imports broader than their
actual use. Its standalone Node evidence script relies on the Node global
without declaring it to ESLint. The resumable harness uses a literal temporary
directory fallback and retains an unused dynamic method assignment.

## Implementation

1. Narrow the manifest-preflight imports to the annotations and runtime
   constructors actually used.
2. Import Node's process module explicitly in the Firefox evidence script.
3. Use `tempfile.gettempdir()` for the harness root boundary and remove the
   unused bound-method assignment.
4. Run targeted non-test lint/security checks and whitespace validation.

## Documentation decision

No architecture documentation changes are needed. This task only removes
static-analysis defects in Phase 52 support code and preserves existing
runtime contracts.

## Success criteria

The listed files pass the scoped Trunk check with no new findings, the diff
has no whitespace errors, and no test source or test execution is involved.
