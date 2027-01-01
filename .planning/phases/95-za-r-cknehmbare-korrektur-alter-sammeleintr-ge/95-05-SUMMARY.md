---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "05"
subsystem: catalog-read-boundaries
tags: [manifest, streaming, visibility]
requires: [95-04]
provides: [manifest-owner-join, streaming-name-revalidation]
affects: [catalog-correction-followup]
tech-stack:
  added: []
  patterns: [dormant-public-catalog-boundary]
key-files:
  modified: [backend/handler/database/download_manifest_access.py, backend/endpoints/streaming.py, docs/BACKEND_ARCHITECTURE.md]
decisions: [Preserve active session controls and retain both closed guards]
metrics:
  completed: 2027-01-01
---

# Phase 95 Plan 05: Manifest and streaming reader boundaries

The manifest plan-entry query now joins its own manifest before owner and visibility checks. Restricted streaming responses revalidate cached ROM names without interrupting claims or control operations. Ordinary production visibility remains unchanged.

## Evidence and limits

Runtime commit `2a2a5da8e` passed focused compilation, Trunk and three isolated synthetic probes. Details, substitutions and open order/token and transition cases are in `WAVE-5-CHECKS.md`. This does not establish correction activation, supported-dialect or production Redis safety. The two guards remain closed. Existing `streaming.py` exceeds 500 lines; extracting its coupled streaming responsibilities is a separate follow-up.

## Deviations from Plan

The order trace identified `observe_download_order_attempt` as a visibility-sensitive writer response; it is outside this reader-only package and remains an activation prerequisite. The orchestrator owns the required Storybook counter and metadata updates. No permanent tests were added.

## Self-Check: PASSED

Runtime commit and referenced report exist; scoped checks and synthetic observations are recorded with their limits.
