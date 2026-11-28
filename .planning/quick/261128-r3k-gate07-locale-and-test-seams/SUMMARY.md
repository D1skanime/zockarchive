---
id: 261128-r3k
status: complete
job_id: 261127-4490
---

# Summary: Gate07 locale contracts and test seams

## Cause

The accepted phase added three download-stage error keys to every ROM locale
and one settings key, but the approved semantic-digest fixtures had not been
updated. The ROM additions were English outside German and were not sorted.
Three component tests also retained pre-extraction assumptions: the classic
match update was inline, exclusions used a separate local config write, and
component files were initially hidden.

## Implementation

- Translated and sorted the three new download messages in all 18 locales.
- Updated only approved locale digest fixtures for the scoped ROM and Settings
  changes.
- Kept assertions meaningful while aligning them with `submitClassicMatch`,
  atomic exclusion acknowledgement in the removal response, and the visible
  component-file contract. The shared `@v2/lib` test mock now exposes `ZAAlert`.
- The authorised completed ZA job `261116-ffb0` was rechecked as accepted.
  Its exact `za-261116-ffb0-phase46-uat_default` network had zero endpoints,
  matched the authorised compose project and was removed without force. No
  container, volume, data or global Docker setting was changed.

## Runner handoff

The targeted cleanup completed. Restarting the job's systemd unit from this
non-interactive session was refused because no user DBus session is available.
The documented `ki-run gate` fallback was also refused before running checks:
its manual output directory is read-only in this job sandbox. The job now
reports `wartend` with its unit inactive, so the runner host must resume the
gate outside this sandbox. No manual full suite was started.

## Verification

- Eight directly affected Vitest files: 155 passing tests.
- `npm run typecheck` passed.
- `check_i18n_locales.py` and `check_i18n_sorted.py` passed.
- The full suite was not run. The Gate runner owns it.
