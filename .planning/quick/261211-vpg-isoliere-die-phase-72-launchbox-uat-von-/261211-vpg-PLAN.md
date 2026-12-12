---
quick_id: 261211-vpg
title: Isolate Phase 72 LaunchBox UAT from external search providers
status: complete
created: 2026-12-11
---

# Isolated local LaunchBox UAT providers

## Goal

Make only the retained Phase 72 UAT app deterministic for manual metadata
search. Preserve its database, Valkey state, login session configuration,
account, fixtures, and compose project.

## Tasks

1. Override every external manual-search provider in the temporary app service
   so inherited production-like credentials cannot contribute merged matches.
   Keep local LaunchBox enabled, its remote import disabled, and its remote
   cache empty.
2. Add the missing local LaunchBox by-ID lookup revealed by the isolated probe.
   This is required because a confirmed local ID must remain resolvable for a
   later typo-named scan even when the remote cache is intentionally empty.
3. Reload only the app service with the existing persistent resources. Do not
   reset, recreate, or write labels to the UAT database. Verify the local
   `Diablo` result set contains only the four fixture IDs, confirm the
   manual-confirmation and scan paths select and consume the LaunchBox
   identifier, and update the UAT guide with the exact isolated provider state
   and evidence limits.

## Acceptance criteria

- A local `Diablo` search exposes only fixture candidates 720301 to 720304,
  with no external IDs or remotely sourced cover data.
- A manual selection sends only the LaunchBox ID, so the learning recorder
  selects `launchbox`; an exact later scan resolves that local ID without a
  remote cache entry.
- The human retains the existing login and performs all UI confirmations,
  labels, scan execution, and unmatch operations.
