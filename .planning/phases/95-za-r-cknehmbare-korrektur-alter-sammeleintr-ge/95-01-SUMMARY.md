---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
plan: "01"
subsystem: catalog-read-boundary
tags: [inventory, visibility, cache]
requires: [phase-94-catalog-foundation]
provides: [bounded-reader-cache-inventory]
affects: [95-02, 95-03, 95-04, 95-05, 95-06, 95-07]
tech-stack:
  added: []
  patterns: [closed-guards, physical-public-separation]
key-files:
  created: [95-READER-MATRIX.md, WAVE-1-CHECKS.md]
  modified: []
key-decisions:
  - Recheck stale activity, streaming and netplay projections before any future suppression activation.
  - Preserve physical scan and recovery reads; source tracing is not runtime evidence.
---

# Phase 95 Plan 01: Reader and cache inventory summary

The source inventory maps catalog, relationship, permission, physical scan and
derived-cache entry points to their planned owners and records synthetic cases
still required. It identified stale activity, streaming and netplay projections
outside the initial ownership lists; the revision gate was invoked and the
orchestrator assigned them to plans 07, 05 and 06. The matrix explicitly retains
unresolved cases and does not claim an exhaustive proof of all application reads.

## Evidence and limitations

Source inspection at `467a3847a1248eb87a022c6aca040219c74a2019`, the exact
commands and their outcomes are in `WAVE-1-CHECKS.md`. The normal production
predicate remains unrestricted and both coverage guards still unconditionally
raise. No runtime or database fixture was exercised here; the listed expected
outcomes await the assigned isolated probes. Phase 94 evidence is inherited only
with its stated substitutions and limits. No production file changed.

## Deviations

The initial inventory uncovered relevant unowned readers, so the explicit
plan-revision gate was followed before execution of further plans. No product
code was edited. The orchestrator is responsible for the independent plan
review, wave counter, commit and state/roadmap coordination.

## Self-Check

The matrix and wave report exist in the phase directory. Task and metadata
commits are pending orchestrator coordination; no commit is claimed here.
