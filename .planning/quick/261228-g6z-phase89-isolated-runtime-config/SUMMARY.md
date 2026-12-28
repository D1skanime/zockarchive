---
quick_id: 261228-g6z
status: complete
completed: 2026-12-28
commit: 738fd846feaf970a9eca041a5c0abef321a3082c
---

# Isolated Phase 89 smoke runtime configuration summary

The disposable smoke runner now supplies nonce-bound MariaDB, Valkey and
application-secret configuration through reviewed `PHASE89_*` inputs. It uses
an internal Docker network without published ports, migrates each exact source
checkout, seeds real migrated learning and catalog projections, invokes the
real profiler, and records a bounded redacted failure excerpt when a stage
fails. Its cleanup removes only owned containers and anonymous volumes, then
confirms the owned network and containers are absent.

The exact foreground `--scale smoke` run measured immutable main
`44262e34b8caf1276f7f41c1001469d564c5172a` and branch
`738fd846feaf970a9eca041a5c0abef321a3082c`. Both rows observed exact hits and
an OPEN miss, recorded 1,638,400 data bytes and 5,324,800 index bytes, and
ended with `confirmed_absent` cleanup. The value-free manifest is retained at
`/tmp/za-phase89-smoke-vkvapf8x/phase89-harness-manifest.json` for Root UAT.

Scoped Trunk formatting/checking, Python compilation and whitespace validation
passed. No tests, browser automation, provider request, NAS scan, Dev/UAT/Prod
access, deployment, merge, push or release occurred. The 100k/500k profiles,
HTTP/API latency and complete scan-job parallelism remain OPEN.
