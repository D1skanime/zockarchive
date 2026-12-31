---
quick: 261231-16o
status: complete
---
# Result

The storage extraction omitted the `_open_root` compatibility export while catalog collection cleanup still imports it from `storage_access`. The original facade now re-exports the identical core function; the descriptor security implementation is unchanged. A static audit of the six split modules found no other missing direct, relative or recognizable module-attribute imports; arbitrary dynamic paths are not exhaustively proven.

# Verification

Inside the existing `pgdp-dev` container, the complete `import main` startup import graph succeeded and the facade and core functions were verified identical. Sentry was disabled for the child process; the application startup lifecycle, migrations and network providers were not invoked. This verifies imports, not an independently running HTTP server. Focused lint and line-count checks passed. No new tests or test suites were run. Earlier passed UAT evidence is retained; the failed deployment started no scan. The orchestrator must deploy the new exact commit for the pending human Wave 6 retry.
