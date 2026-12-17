# Root handoff: frontend Vitest exit mismatch

## Retained evidence

`regression/frontend-unit/attempt-e2d9e725082447deb71ede19f0af3169/`
contains one valid JSON report and an authenticated process receipt. The report
has 530 passed suites and 1923 passed assertions, with no failed or pending
assertions. Its `success` field is true. The receipt hash matches the report,
but records return code 1 without a signal.

## Cause

This is not a zero exit code that was ignored. Vitest 4.1.11's JSON reporter
computes `success` from suite and assertion state only. It does not serialize
the `unhandledErrors` collection. Vitest's runner independently sets
`process.exitCode = 1` when that collection is non-empty. The stored JSON thus
cannot recover the original unhandled-error payload after the process ended.

The central fail-closed result is correct: `ki/regression_tests.py`,
`checked_process`, rejects return code 1 without a failed parsed test. The
diagnostic gap originates in `ki/regression_other.py`, `other_runner`, where
the frontend command uses only `--reporter=json` and combines output streams
in the sole JSON log.

## Required central correction

For a future targeted or full frontend run, have the central runner retain both
a machine-readable JSON report and a separate human-readable Vitest reporter
(for example `default` or `verbose`). Vitest supports per-reporter output-file
arguments. Parse the JSON artifact for individual test evidence while keeping
the human-readable artifact and process receipt for unhandled errors, reporter
errors, and runner shutdown diagnostics. Do not treat return code 1 as passed.

No ZockArchive product or test code change is justified from the retained
evidence. Re-running the 1923-test suite would violate the scoped-regression
rule; all available frontend assertions are already passing and no individual
frontend test remains open to retry.
