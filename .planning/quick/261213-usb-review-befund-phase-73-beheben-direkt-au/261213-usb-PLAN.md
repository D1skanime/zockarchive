---
quick_id: 261213-usb
job_id: 261213-26a4
title: Separate overview collection meanings
status: planned
tasks: 2
---

# Quick Task 261213-usb: Separate Overview Collection Meanings

## Scope

Resolve the review finding where provider metadata collections and personal ZA
collection tiles were adjacent with the same visible label. Keep provider
collections directly after game modes as approved, and leave all data,
placement, links, and tile behavior untouched.

## Tasks

### 1. Distinguish personal collections from provider metadata

- **Files:** `OverviewMetadataGroups.vue`
- **Action:** Retain the provider `Sammlungen` InfoGrid row at its approved
  position. Label the following personal ZA collection-tile row with the
  existing localized `rom.manage-collections` wording and add a local visual
  separator for that structurally different tile list.
- **Verify:** frontend typecheck and production build, no test suite.
- **Done:** A game with both collection kinds no longer shows two adjacent,
  indistinguishable collection labels.

### 2. Record review repair

- **Files:** quick SUMMARY, `.planning/STATE.md`
- **Action:** Document the confirmed finding, exact retained provider ordering,
  verification, and browser handoff.
- **Verify:** `git diff --check`.
- **Done:** Quick artifacts and commit preserve the review evidence.
