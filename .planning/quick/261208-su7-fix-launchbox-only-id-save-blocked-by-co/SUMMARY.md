---
quick_id: 261208-su7
status: complete
---

# Summary

## Result

An unchanged `url_cover` submitted by the ROM edit form no longer enters the
searched-cover or legacy cover-download path. A LaunchBox-only identifier edit can
therefore persist while an explicitly deleted retained cover stays suppressed.

## Scope

- Changed cover URLs still use the existing searched-cover validation and suppression
  checks.
- Existing LaunchBox Banner projection, role quota, provenance, deduplication and
  active-media protection were left intact.
- No provider requests, media refreshes, database writes, or test suites were run.

## Verification

- `trunk fmt` and `trunk check` passed for the changed backend and documentation files.
- Python 3.13 compilation passed for `endpoints/roms/__init__.py`.
- Frontend typecheck and production build passed. The build retained pre-existing
  CSS `:deep` and third-party PDF `eval` warnings.
- No browser process or browser-control endpoint is available to this agent. The
  requested authenticated Hades UAT remains for Root's existing browser session.
