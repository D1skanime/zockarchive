---
phase: 93
plan: "01"
subsystem: scan
tags: [filesystem, classification, safety]
requires: [mapping-read-context]
provides: [conservative-folder-classification]
affects: [hierarchical-inventory]
tech-stack:
  added: []
  patterns: [mapping-bound-observations, bounded-descriptors]
key-files:
  created: [backend/handler/scan_folder_classification.py]
  modified: [docs/BACKEND_ARCHITECTURE.md]
key-decisions:
  - Platform primary extensions are supplied by the caller; unresolved and mixed evidence requires review.
metrics:
  completed: 2026-12-30
---

# Phase 93 Plan 01: Folder Classification Summary

Mapping-authorized bounded observations now produce conservative structure
decisions and protect verified descriptor and Dreamcast archive groups.

## Delivery and verification

- Commit `de740033f` adds the classification contract and domain documentation.
- Scoped Trunk, Python 3.13 compilation and `git diff --check` passed. The
  system Python compilation initially failed on unwritable existing bytecode
  directories; the successful run used a temporary bytecode cache.
- A temporary read-only capability probe classified two arbitrary GB files as
  a collection, one GB file as a game, mixed files as uncertain, a CUE and its
  BIN as a single game, and a parent-traversal playlist as uncertain.
- Separate temporary probes classified a GDI track, an M3U containing a CUE,
  a complete Dreamcast archive disc sequence, a PS3 marker and a PC installer
  with payload as single games. These are small synthetic observations.
- No provider, NAS, browser, deployment, new tests, or test suite was used.

## Integration and open verification

`classify_folder` accepts a `MappingReadContext`, mapping-relative path,
platform slug, platform-specific primary extensions and optional classified
child states. The caller owns freshness and must supply trustworthy extensions.
No authoritative extension mapping was located in the existing ROM handler;
the integration must resolve this before asserting general platform coverage.
The contract has not yet been wired into the scanner. The probes do not prove
general platform coverage or race safety. Human Dev UAT remains due.

## Deviations from Plan

The planned integration into `roms_handler.py` was not needed for the standalone
contract; downstream inventory integration owns invocation. Wave reporting and
Storybook counting are coordinated by the phase orchestrator.

## Self-Check: PASSED

The created module and commit were confirmed in the checkout.
