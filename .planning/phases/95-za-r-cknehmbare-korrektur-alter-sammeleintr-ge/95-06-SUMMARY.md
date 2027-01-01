---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "06"
subsystem: backend
tags: [catalog-visibility, play-history, netplay]
requires: [95-05]
provides: [netplay-visibility-boundary, reader-evidence]
affects: [catalog-suppression, netplay]
tech-stack:
  added: []
  patterns: [dormant-public-visibility]
key-files:
  modified: [backend/handler/netplay_handler.py, backend/endpoints/netplay.py, backend/endpoints/sockets/netplay.py, docs/BACKEND_ARCHITECTURE.md]
decisions:
  - Preserve legacy rooms and unrestricted behavior; untrusted room binding blocks suppression.
metrics:
  completed: 2027-01-01
---

# Phase 95 Plan 06: Detailed loading and play history

Netplay list, open and join now consult the dormant public catalog policy for
parseable room IDs; the untrusted client binding remains an activation blocker.
The synthetic detail and play-history probes confirm normal and restricted
paths within their substitutions, including physical and missing-owner reads.

## Tasks and commits

- Reader and Netplay boundary, architecture contract: `43af8dc22`.
- Isolated observations and limits: `WAVE-6-CHECKS.md`.

## Deviations from plan

Tasks were committed together because architecture documentation describes the
same Netplay boundary. The synthetic observations cannot prove trusted room
identity or policy-transition concurrency, so these remain explicitly open and
both guards remain closed. No permanent tests were added before acceptance.

## Self-Check: PASSED

The modified files and commit `43af8dc22` exist. See the wave report for exact
commands, results and limitations.
