---
title: "Repair post-acceptance regression contracts"
status: in_progress
date: 2026-12-26
---

# Quick plan

1. Reconcile the locale integrity baselines with the reviewed catalog copy,
   while retaining the all-keys/non-brand-semantics contract.
2. Update direct test doubles and assertions to the accepted media, IGDB, and
   path-aware ScreenScraper contracts; do not weaken product behavior.
3. Run only the reported locale test and the three directly affected backend
   test modules in the isolated Phase-34 harness, then record and commit the
   result.
